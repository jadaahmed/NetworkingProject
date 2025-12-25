# Networking Project — UDP Multiplayer Game State Synchronization

## Overview

This project implements a simple multiplayer game over UDP where multiple clients compete to acquire cells in a discrete 2D grid. The server maintains the authoritative state and sends periodic snapshots to all connected clients. Clients display the game state in a GUI and collect telemetry metrics, including latency, jitter, and bandwidth.

Although packet capture was considered for metrics collection, **we opted for application-level instrumentation**. This avoids packet direction ambiguity and allows precise latency and jitter measurement at the instant of reception, consistent with real-world telemetry systems.

## Features

- **UDP-based client-server architecture**  
- **Discrete 2D grid game**: players acquire static cells  
- **Authoritative server snapshots**: clients apply server state directly  
- **Metrics collection**: latency, jitter, bandwidth per client, server CPU usage
- **GUI for clients**: interactive grid display  
- **Automatic CSV generation** for metrics, with merge functionality  
- **Plots generation**: Latency vs updates per second, Latency vs packet loss, Jitter vs updates per second, Jitter vs packet loss, and Bandwidth vs packet loss


## Justification for Excluding Perceived Position Error

Perceived position error is commonly used in real-time multiplayer games where entities move continuously and clients perform local prediction or interpolation, allowing a measurable divergence between the client’s predicted position and the authoritative server state.

In our system, the game world is modeled as a **discrete 2D grid** where players acquire static cells rather than moving in continuous space. The server sends authoritative state updates in the form of snapshots, and the client applies these snapshots directly without prediction or interpolation.

As a result, there is no notion of continuous position and no client-side estimation that could diverge from the server’s state. Each cell’s ownership is either correct or not, and any discrepancy would manifest as a state inconsistency rather than a positional error.

Therefore, **perceived position error is not a meaningful or applicable metric** for this game model and was intentionally excluded from our evaluation.

## Video Demonstration

A complete video demonstration of the project was recorded and uploaded to Google Drive, as required.

The video includes:

- Running the server and multiple clients

- Live interaction with the GUI grid game

- Explanation of the client–server communication

- Overview of the test scripts

- Inspection of generated test results, CSV files, and packet captures

- Demonstration of the full testing workflow

**Video Demo Link:**
https://drive.google.com/drive/folders/1QuRRCFesQ2PdJIatdl45vgnEKX8I3sy_?usp=sharing

## Project Structure

**NetworkingProject/**

├─ client.py

├─ server.py

├─ protocol.py

├─ README.md

├─ game.py

├─ merge_csvs.py

├─ plot_results.py

├─ plots/

├─ tests/

└─ test_results/

## Running the Project
**In order to run all tests:**
- **Simply** open a powershell terminal inside the NetworkingProject folder
- **Run**: chmod +x merge_csvs.py
- **Change directory** to the tests folder: cd tests
- **Run**: chmod +x *.sh
- **And finally**, run: ./run_all_tests.sh
- **Start playing** the multiplayer game through the GUI terminals opened to generate real-time client/server packets
- **Each test lasts only 60 seconds**, grid size can be modified directly inside the server.py file through the variable GRID_SIZE and player names can be updates through the individual test script files
- **After all tests are finished**, packet captures are generated as well as tests csv files; merge_csvs.py is run and all server, client and joined metrics are produced for each test in their respective test results folder

## Metrics Collected

- **Client-side:**

    - Latency per snapshot

    - Jitter

    - Bandwidth per client

- **Server-side:**

    - Packets sent/received

    - CPU utilization

    - Snapshot updates per second

## Reported Mean, Median and 95th percentile

- **Baseline test:**
  - Latency: 0.211254, 0.184006, 0.308745
  - Jitter: 0.083601, 0.022813, 0.170083
- **Loss 2% test:**
  - Latency: 0.241428, 0.185166, 0.317061
  - Jitter: 0.13976, 0.025819, 0.178216
- **Loss 5% test:**
  - Latency: 0.385484, 0.177106, 0.281854
  - Jitter: 0.44157, 0.021145, 0.144978
- **Delay 100ms test:**
  - Latency: 0.228657, 0.186108, 0.326762
  - Jitter: 0.112456, 0.024321, 0.199867

## Automated Plot Generation

In addition to CSV generation and merging, the project includes a dedicated plotting script that generates visualizations directly from the merged metrics.

**Plotting Script**

- The plotting file reads:

  - merged_metrics.csv

  - server_metrics.csv

- It produces multiple plots, including:

    - Latency vs updates per second

    - Latency vs packet loss

    - Jitter vs updates per second

    - Jitter vs packet loss

    - Bandwidth vs packet loss

- Latency and jitter plots are automatically zoomed to the expected range to clearly visualize normal behavior while ignoring rare spikes.

## Notes

- The 5% packet loss test may occasionally prevent some clients from receiving the join acknowledgment, causing the GUI not to display. This is expected behavior due to UDP unreliability under high packet loss.

- All metrics were collected using application-level instrumentation rather than raw packet capture for accuracy and clarity.

- The test results folder contains csv files and pcaps from the latest run for each test

