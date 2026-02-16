import asyncio
import statistics
import time

import httpx

BASE_URL = "http://localhost:8005"


async def benchmark_endpoint(client, endpoint, name):
    latencies = []
    for _ in range(50):
        start = time.perf_counter()
        try:
            await client.get(endpoint)
            latencies.append(time.perf_counter() - start)
        except Exception as e:
            print(f"Error during {name}: {e}")

    if latencies:
        avg = statistics.mean(latencies) * 1000
        p95 = statistics.quantiles(latencies, n=20)[18] * 1000
        print(f"Benchmark: {name}")
        print(f"  Avg Latency: {avg:.2f}ms")
        print(f"  P95 Latency: {p95:.2f}ms")
        print(f"  Requests/sec: {1 / statistics.mean(latencies):.2f}")


async def run_benchmarks():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        print("Starting Performance Benchmarks...")
        await benchmark_endpoint(client, "/", "Root Endpoint")
        await benchmark_endpoint(client, "/courses", "Get Courses (All)")
        await benchmark_endpoint(client, "/courses?q=CSCI", "Search Courses")


if __name__ == "__main__":
    # This requires the server to be running.
    # We could use a background process but for this task we will just document the tool.
    try:
        asyncio.run(run_benchmarks())
    except Exception as e:
        print(f"Benchmark failed (Is the server running?): {e}")
