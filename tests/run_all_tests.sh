#!/bin/bash

./baseline_test.sh
./loss2_test.sh
./loss5_test.sh
./delay100_test.sh

echo "Merging client and server CSVs..."
python3 ../merge_csvs.py

./clear_netem.sh

echo "Generating plots from csv..."
python3 ../plot_results.py

echo "CSV merge completed."
