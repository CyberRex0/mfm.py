import time
import mfmpy as mfm


mfm_text = ""

with open('sample_mfm.txt', 'r') as f:
    mfm_text = f.read()

elapsed_times = []

for _ in range(100):
    start_time = time.perf_counter()

    res = mfm.parse(mfm_text)

    end_time = time.perf_counter()

    elapsed_times.append((end_time - start_time) * 1000)

average_time = sum(elapsed_times) / len(elapsed_times)
print(f"Average parsing time: {average_time:.4f} ms")

