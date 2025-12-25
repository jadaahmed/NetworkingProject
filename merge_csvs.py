import os
import csv
import glob
import bisect


tests = ["baseline", "loss2", "loss5", "delay100"]

for test in tests:
    test_folder = f"../test_results/{test}"
    output_file = os.path.join(test_folder, "merged_metrics.csv")

    server_csv = os.path.join(test_folder, "server_metrics.csv")
    if not os.path.exists(server_csv):
        print(f"No server_metrics.csv found for test {test}, skipping...")
        continue

    server_times = []
    server_cpu = []

    with open(server_csv, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ts = float(row["time_ms"])
            cpu = float(row["cpu_percent"])
            server_times.append(ts)
            server_cpu.append(cpu)


    def get_cpu_for_timestamp(ts_ms):
        idx = bisect.bisect_left(server_times, ts_ms)
        if idx == 0:
            return server_cpu[0]
        elif idx >= len(server_times):
            return server_cpu[-1]
        else:
            return server_cpu[idx] if abs(server_times[idx] - ts_ms) < abs(server_times[idx-1] - ts_ms) else server_cpu[idx-1]


    client_files = sorted(glob.glob(os.path.join(test_folder, "client_*_metrics.csv")))

    if not client_files:
        print(f"No client CSV files found for test {test}, skipping...")
        continue

    merged_rows = []

    for client_file in client_files:
        with open(client_file, newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ts_ms = float(row["recv_time_ms"])
                row["cpu_percent"] = get_cpu_for_timestamp(ts_ms)
                merged_rows.append(row)



    fieldnames = [
        "client_id",
        "snapshot_id",
        "seq_num",
        "server_timestamp_ms",
        "recv_time_ms",
        "latency_ms",
        "jitter_ms",
        "bandwidth_per_client_kbps",
        "cpu_percent"
    ]

    with open(output_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(merged_rows)

    print(f"Merged CSV written for test '{test}' -> {output_file}")
