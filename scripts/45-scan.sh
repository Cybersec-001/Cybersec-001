#!/usr/bin/env bash
# Runs envguard on itself and on a tiny demo project, saves the raw output for the profile card.
set -u
mkdir -p data work
[ -d work/envguard ] || git clone -q --depth 1 https://github.com/Cybersec-001/envguard.git work/envguard
mkdir -p work/demo
printf 'import os\nDB = os.getenv("DATABASE_URL")\nAWS_KEY = "%s"\n' "AKIA""IOSFODNN7EXAMPLE" > work/demo/app.py
printf 'SECRET=\n' > work/demo/.env.example
( cd work/envguard && PYTHONPATH=. python3 -m envguard check . --exclude tests > ../../data/scan_self.txt; true )
( cd work/envguard && PYTHONPATH=. python3 -m envguard check ../demo > ../../data/scan_demo.txt; true )
