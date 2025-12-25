#!/bin/bash

IFACE="eth0"

sudo tc qdisc del dev $IFACE root 2>/dev/null

echo "[netem] cleared on $IFACE"
