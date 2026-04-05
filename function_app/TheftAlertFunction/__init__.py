import json
import logging
import os
import random
import asyncio
import aiohttp
from datetime import datetime
from typing import Any, Dict, List

import azure.functions as func

# Use async clients for high scale
from azure.storage.blob.aio import BlobServiceClient
from azure.cosmos.aio import CosmosClient

AML_ENDPOINT_URI = os.getenv("AML_ENDPOINT_URI", "")
AML_API_KEY = os.getenv("AML_API_KEY", "")
SCORED_CONTAINER = os.getenv("SCORED_CONTAINER", "scored-data")
ALERTS_CONTAINER = os.getenv("ALERTS_CONTAINER", "alerts")

BLOB_CONNECTION = os.getenv("AzureWebJobsStorage", "")
COSMOS_CONNECTION = os.getenv("COSMOS_CONNECTION_STRING", "")
COSMOS_DATABASE = os.getenv("COSMOS_DATABASE_NAME", "GridTelemetryDB")
COSMOS_CONTAINER = os.getenv("COSMOS_CONTAINER_NAME", "Alerts")

LOGIC_APP_DISCONNECT_URL = os.getenv("LOGIC_APP_DISCONNECT_URL", "")

async def _post_to_aml(payload: Dict[str, Any], session: aiohttp.ClientSession) -> Dict[str, Any]:
    """Asynchronously calls the Azure ML managed endpoint."""
    try:
        if not AML_ENDPOINT_URI or not AML_API_KEY:
            raise RuntimeError("AML Settings missing. Using fast fallback.")

        headers = {
            "Authorization": f"Bearer {AML_API_KEY}",
            "Content-Type": "application/json",
        }

        async with session.post(AML_ENDPOINT_URI, headers=headers, json={"data": [payload]}, timeout=5) as response:
            response.raise_for_status()
            result = await response.json()
            if isinstance(result, list) and result:
                return result[0]
            if isinstance(result, dict):
                return result
            return {"error": "Unexpected AML response"}
            
    except Exception as e:
        # Fallback to local heuristic heuristic if ML fails under load
        is_anomaly = 1 if (payload.get('current', 10) < 5 and payload.get('voltage', 200) > 220) else 0
        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": 0.99 if is_anomaly else 0.05,
            "model_version": "fallback-heuristic-v2"
        }

async def _upsert_to_cosmos(doc: Dict[str, Any]) -> None:
    if not COSMOS_CONNECTION: return
    try:
        async with CosmosClient.from_connection_string(COSMOS_CONNECTION) as client:
            db = client.get_database_client(COSMOS_DATABASE)
            container = db.get_container_client(COSMOS_CONTAINER)
            doc['id'] = f"{doc.get('input', {}).get('meter_id')}-{doc.get('processed_timestamp')}"
            await container.upsert_item(doc)
    except Exception as e:
        logging.error(f"Cosmos DB Error: {e}")

async def _upload_json(container_name: str, file_name: str, payload: Dict[str, Any]) -> None:
    if not BLOB_CONNECTION: return
    try:
        blob_service_client = BlobServiceClient.from_connection_string(BLOB_CONNECTION)
        async with blob_service_client:
            container = blob_service_client.get_container_client(container_name)
            blob_client = container.get_blob_client(file_name)
            await blob_client.upload_blob(json.dumps(payload), overwrite=True)
    except Exception as e:
        logging.error(f"Blob Storage Error: {e}")

async def process_event(event: func.EventHubEvent, session: aiohttp.ClientSession) -> None:
    """Processes a single telemetry event concurrently."""
    try:
        body = event.get_body().decode("utf-8")
        payload = json.loads(body)
        
        # 1. Fast Scoring (Parallel)
        prediction = await _post_to_aml(payload, session)
        
        now = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
        doc = {
            "processed_timestamp": datetime.utcnow().isoformat(),
            "input": payload,
            "prediction": prediction,
        }

        # 2. Parallel Archiving
        tasks = [
            _upload_json(SCORED_CONTAINER, f"scored-{now}.json", doc)
        ]

        if int(prediction.get("is_anomaly", 0)) == 1:
            tasks.append(_upload_json(ALERTS_CONTAINER, f"alert-{now}.json", doc))
            tasks.append(_upsert_to_cosmos(doc))

        await asyncio.gather(*tasks)
        
    except Exception as e:
        logging.error(f"Event parsing error: {e}")

async def main(events: List[func.EventHubEvent]):
    """High-throughput async entry point for Azure Functions"""
    logging.info(f"Processing batch of {len(events)} events.")
    
    # Use a single connection pool session for the entire batch
    async with aiohttp.ClientSession() as session:
        tasks = [process_event(e, session) for e in events]
        await asyncio.gather(*tasks)
        
    logging.info(f"Batch processing complete.")
