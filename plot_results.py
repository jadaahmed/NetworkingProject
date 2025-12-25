import os
import pandas as pd
import matplotlib.pyplot as plt

tests = ["baseline", "loss2", "loss5", "delay100"]

loss_map = {
    "baseline": 0,
    "loss2": 2,
    "loss5": 5,
    "delay100": 0
}

MAX_EXPECTED_LATENCY_MS = 1.0  # expected normal latency range for zoomed plots
MAX_EXPECTED_JITTER_MS = 1.0   # expected normal jitter range for zoomed plots

OUT_DIR = "./plots"
os.makedirs(OUT_DIR, exist_ok=True)

all_data = []


for test in tests:
    test_folder = f"./test_results/{test}"
    merged_file = os.path.join(test_folder, "merged_metrics.csv")
    server_file = os.path.join(test_folder, "server_metrics.csv")

    if not os.path.exists(merged_file) or not os.path.exists(server_file):
        print(f"Skipping {test}, required CSV missing")
        continue

    merged_df = pd.read_csv(merged_file)
    server_df = pd.read_csv(server_file)

    for col in ["latency_ms", "jitter_ms", "bandwidth_per_client_kbps"]:
        merged_df[col] = pd.to_numeric(merged_df[col], errors="coerce")

    merged_df["server_timestamp_ms"] = pd.to_numeric(
        merged_df["server_timestamp_ms"], errors="coerce"
    )
    server_df["time_ms"] = pd.to_numeric(server_df["time_ms"], errors="coerce")

    merged_df = merged_df.dropna(
        subset=["latency_ms", "jitter_ms", "server_timestamp_ms"]
    )

    merged_df = merged_df[
        (merged_df["latency_ms"] >= 0) &
        (merged_df["jitter_ms"] >= 0)
    ]

    merged_df = pd.merge_asof(
        merged_df.sort_values("server_timestamp_ms"),
        server_df[["time_ms", "updates_per_second"]].sort_values("time_ms"),
        left_on="server_timestamp_ms",
        right_on="time_ms",
        direction="nearest"
    )

    merged_df["loss_percent"] = loss_map[test]
    merged_df["test_name"] = test

    all_data.append(merged_df)

combined_df = pd.concat(all_data, ignore_index=True)

bad_latency = combined_df[combined_df["latency_ms"] > MAX_EXPECTED_LATENCY_MS]
if not bad_latency.empty:
    print("⚠️ Unexpected latency values detected:")
    print(bad_latency["latency_ms"].describe())
else:
    print("✅ All latency values are within expected < 1 ms range")

bad_jitter = combined_df[combined_df["jitter_ms"] > MAX_EXPECTED_JITTER_MS]
if not bad_jitter.empty:
    print("⚠️ Unexpected jitter values detected:")
    print(bad_jitter["jitter_ms"].describe())
else:
    print("✅ All jitter values are within expected < 1 ms range")

print("Latency summary:")
print(combined_df["latency_ms"].describe())
print("Jitter summary:")
print(combined_df["jitter_ms"].describe())


def scatter_plot(x, y, xlabel, ylabel, title, filename, y_max=None, y_ticks=None):
    plt.figure(figsize=(6, 4))
    plt.scatter(x, y, alpha=0.6, s=8)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True)

    if y_max is not None:
        plt.ylim(0, y_max)
    if y_ticks is not None:
        plt.yticks(y_ticks)

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, filename), dpi=150)
    plt.close()


# 1. Latency vs Updates per Second (zoomed)
scatter_plot(
    combined_df["updates_per_second"],
    combined_df["latency_ms"],
    "Updates per Second",
    "Latency (ms)",
    "Latency vs Updates per Second",
    "latency_vs_ups.png",
    y_max=MAX_EXPECTED_LATENCY_MS,
    y_ticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
)

# 2. Latency vs Loss Rate (zoomed)
scatter_plot(
    combined_df["loss_percent"],
    combined_df["latency_ms"],
    "Loss Rate (%)",
    "Latency (ms)",
    "Latency vs Loss Rate",
    "latency_vs_loss.png",
    y_max=MAX_EXPECTED_LATENCY_MS,
    y_ticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
)

# 3. Jitter vs Updates per Second (zoomed)
scatter_plot(
    combined_df["updates_per_second"],
    combined_df["jitter_ms"],
    "Updates per Second",
    "Jitter (ms)",
    "Jitter vs Updates per Second",
    "jitter_vs_ups.png",
    y_max=MAX_EXPECTED_JITTER_MS,
    y_ticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
)

# 4. Jitter vs Loss Rate (zoomed)
scatter_plot(
    combined_df["loss_percent"],
    combined_df["jitter_ms"],
    "Loss Rate (%)",
    "Jitter (ms)",
    "Jitter vs Loss Rate",
    "jitter_vs_loss.png",
    y_max=MAX_EXPECTED_JITTER_MS,
    y_ticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
)

# 5. Bandwidth vs Loss Rate (full scale)
scatter_plot(
    combined_df["loss_percent"],
    combined_df["bandwidth_per_client_kbps"],
    "Loss Rate (%)",
    "Bandwidth per Client (kbps)",
    "Bandwidth vs Loss Rate",
    "bandwidth_vs_loss.png"
)

print(f"✅ Plots saved in folder: {OUT_DIR}")
