#!/bin/bash
echo "Starting BDC Backend Server..."
cd backend
source venv/bin/activate
python start.py
