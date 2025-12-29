import requests
import os
from dotenv import load_dotenv
import subprocess
import json
from utils.docker_utils import get_container_prometheus_id_map, get_container_name_map

load_dotenv()

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL")

if not PROMETHEUS_URL:
    raise ValueError("PROMETHEUS_URL not set in environment variables")

#Get all container names
def get_all_container_names():
    return list(get_container_name_map().values())

#Get usage for specific containers
def get_cpu_metrics(container_name=None):
    container_map = get_container_prometheus_id_map()

    if container_name is None:
        query = 'rate(container_cpu_usage_seconds_total{id=~"/docker/.*"}[1m])'
    else:
        container_id = container_map.get(container_name)
        if not container_id:
            raise ValueError(f"Container name '{container_name}' is not valid")
        query = f'rate(container_cpu_usage_seconds_total{{id="/docker/{container_id}"}}[1m])'
    
    data = fetch_prometheus_data(query)

    results = []
    for item in data:
        name = item["metric"].get("name", item["metric"]["id"].split("/")[-1])
        cpu_per_sec = float(item["value"][1])
        results.append({"container_name": name, "cpu_per_sec": cpu_per_sec})

    return results

def get_memory_metrics(container_name=None):
    container_map = get_container_prometheus_id_map()

    if container_name is None:
        query = 'container_memory_usage_bytes{id=~"/docker/.*"}'
    else:
        container_id = container_map.get(container_name)
        if not container_id:
            raise ValueError(f"Container name '{container_name}' is not valid")
        query = f'container_memory_usage_bytes{{id="/docker/{container_id}"}}'

    data = fetch_prometheus_data(query)

    results = []
    for item in data:
        name = item["metric"].get("name", item["metric"]["id"].split("/")[-1])
        mem_bytes = float(item["value"][1])
        results.append({"container_name": name, "memory_bytes": mem_bytes})

    return results


def fetch_prometheus_data(query: str):
    """
    Executes a Prometheus query and returns the result.
    Raises a descriptive exception on failure.
    """
    try:
        resp = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={"query": query}, timeout=10)
        resp.raise_for_status()  # Raises HTTPError for 4xx/5xx
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"Error connecting to Prometheus: {e}")

    try:
        result = resp.json()
    except ValueError:
        raise ValueError("Failed to parse Prometheus response as JSON")

    if "data" not in result or "result" not in result["data"]:
        raise ValueError(f"Unexpected Prometheus response format: {result}")

    return result["data"]["result"]

