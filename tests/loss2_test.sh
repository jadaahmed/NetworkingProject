#!/bin/bash

IFACE="lo"
TEST_NAME="loss2"
OUT_DIR="../test_results/$TEST_NAME"

mkdir -p "$OUT_DIR"

echo "LOSS 2% TEST"

./clear_netem.sh
sleep 0.5


sudo tc qdisc add dev $IFACE root netem loss 2%

sudo tcpdump -i $IFACE -w "$OUT_DIR/packets.pcap" &
TCPDUMP_PID=$!

sleep 1


OUT_DIR="$OUT_DIR" python3 -u ../server.py > "$OUT_DIR/server.log" 2>&1 &
SERVER_PID=$!

sleep 2


for i in 1 2 3 4; do
    printf "Client$i\n" | OUT_DIR="$OUT_DIR" python3 ../client.py > "$OUT_DIR/client${i}.log" 2>&1 &
done

TEST_DURATION=60
sleep $TEST_DURATION

echo "Stopping processes..."

kill $SERVER_PID
pkill -f client.py
sudo kill $TCPDUMP_PID

./clear_netem.sh

echo "Loss 2% test completed"
