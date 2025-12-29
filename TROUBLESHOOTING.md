# Troubleshooting Guide

## Quick Checks

### 1. Check if Backend is Running
```bash
curl http://localhost:8000/health
```
Should return: `{"status":"healthy","timestamp":"..."}`

### 2. Check Prometheus Connection
```bash
curl http://localhost:8000/debug/metrics
```
This will show:
- If Prometheus is connected
- How many containers are found
- Sample metrics

### 3. Check In-Memory Cache
```bash
curl http://localhost:8000/debug/cache
```
This will show:
- Which containers have data in cache
- How many data points per container

### 4. Check if Scheduler is Running
Look for these messages in backend logs:
- `✅ Scheduler started`
- `📊 Collecting metrics at ...`
- `✅ Collected and stored metrics for X containers`

## Common Issues

### Issue: "No historical data available"

**Possible Causes:**
1. **Scheduler hasn't run yet** - Wait 1-2 minutes after starting the backend
2. **No containers running** - Check with `docker ps`
3. **Prometheus not accessible** - Check if Prometheus is running on port 9090
4. **Metrics not being collected** - Check backend logs for errors

**Solution:**
1. Check `/debug/metrics` endpoint - should show containers
2. Check `/debug/cache` endpoint - should show cached data after a few minutes
3. Check backend logs for collection errors

### Issue: Prometheus Connection Errors

**Check:**
```bash
# Is Prometheus running?
docker ps | grep prometheus

# Can you access Prometheus?
curl http://localhost:9090/api/v1/query?query=up
```

**Solution:**
- Start Prometheus: `docker-compose up -d prometheus`
- Check PROMETHEUS_URL in backend/.env (should be `http://prometheus:9090` for Docker, `http://localhost:9090` for local)

### Issue: No Containers Found

**Check:**
```bash
# List running containers
docker ps

# Check if cAdvisor is running (needed for metrics)
docker ps | grep cadvisor
```

**Solution:**
- Start cAdvisor: `docker-compose up -d cadvisor`
- Start test containers: `docker-compose up -d nginx stress`

### Issue: InfluxDB Connection Errors

**This is OK!** The system will use in-memory cache as fallback.

**To use InfluxDB:**
1. Set `INFLUXDB_TOKEN` in backend/.env
2. Restart backend
3. Check logs for "✅ InfluxDB client initialized"

### Issue: Frontend Not Showing Data

**Check:**
1. Is backend running? `curl http://localhost:8000/health`
2. Is frontend connecting? Check browser console for errors
3. Are metrics being collected? Check `/debug/cache` endpoint
4. Wait 2-3 minutes after starting backend for data to accumulate

## Step-by-Step Verification

1. **Start Infrastructure:**
   ```bash
   docker-compose up -d cadvisor prometheus nginx
   ```

2. **Start Backend:**
   ```bash
   cd backend
   source venv/bin/activate
   uvicorn main:app --reload
   ```

3. **Check Logs:**
   - Should see: `✅ Scheduler started`
   - Should see: `📊 Collecting metrics at ...`
   - Should see: `✅ Collected and stored metrics for X containers`

4. **Wait 2 minutes**, then check:
   ```bash
   curl http://localhost:8000/debug/cache
   ```

5. **Start Frontend:**
   ```bash
   cd frontend
   npm start
   ```

6. **Check Dashboard:**
   - Should show containers in sidebar
   - Should show current metrics
   - After 2-3 minutes, should show historical charts

## Debug Endpoints

- `GET /health` - Check if API is running
- `GET /debug/metrics` - Check Prometheus connection and containers
- `GET /debug/cache` - Check in-memory cache status
- `GET /containers` - List all containers
- `GET /metrics/all` - Get current metrics for all containers

## Still Not Working?

1. Check backend logs for errors
2. Check browser console for frontend errors
3. Verify all services are running: `docker ps`
4. Test Prometheus directly: `curl http://localhost:9090/api/v1/query?query=up`
5. Check if scheduler is running (look for periodic "Collecting metrics" messages)

