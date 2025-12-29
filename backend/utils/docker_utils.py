# docker_utils.py
import subprocess
import json

def get_container_prometheus_id_map():
    """
    Returns a dict mapping container_name -> full container ID (Prometheus ID)
    """
    mapping = {}
    try:
        result = subprocess.run(
            ["docker", "ps", "--no-trunc", "--format", "{{.ID}} {{.Names}}"],
            capture_output=True,
            text=True,
            check=True
        )
        for line in result.stdout.strip().split("\n"):
            if line:
                cid, name = line.split(maxsplit=1)
                mapping[name] = cid
        return mapping
    except Exception as e:
        print("Error building container ID map:", e)
        return {}

def get_container_name_map():
    """
    Returns a dict mapping full container ID -> container_name
    """
    mapping = {}
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{json .}}"],
            capture_output=True,
            text=True,
            check=True
        )
        containers = result.stdout.strip().split("\n")
        for c in containers:
            if c:
                data = json.loads(c)
                mapping[data["ID"]] = data["Names"]
        return mapping
    except Exception as e:
        print("Error fetching container names:", e)
        return {}
