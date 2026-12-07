import requests
import time
import statistics

URL = "http://127.0.0.1:8000/get_id"

payload = {
    "video_id": "https://www.youtube.com/watch?v=FfUE6gtqOB4&list=PLpIkg8OmuX-IBcXsfITH5ql0Lqci1MYPM&index=13",
    "question": "What is Tower of Hanoi?"
}

times = []

for i in range(5):
    start = time.perf_counter()

    response = requests.post(URL, json=payload)

    end = time.perf_counter()

    elapsed = (end - start) * 1000
    times.append(elapsed)

    print(f"Request {i+1}: {response.status_code} | {elapsed:.2f} ms")

print("\n--- BENCHMARK RESULTS ---")
average = statistics.mean(times)
minimum = min(times)
maximum = max(times)

print(f"Average: {average:.2f} ms")
print(f"Minimum: {minimum:.2f} ms")
print(f"Maximum: {maximum:.2f} ms")
