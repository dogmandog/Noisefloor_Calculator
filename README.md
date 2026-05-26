# Noisefloor Calculator

A desktop application for calculating A-weighted noise floor from measurement data (.xlsx or .txt files).

## Features

- Drag-and-drop or manual file selection
- Configurable frequency bandwidth range
- Supports dBV and dBV/√Hz input units
- A-weighted noise floor output

## Requirements

Python 3.10+

```
pip install -r requirements.txt
```

## Run

```
python main_ui.py
```

## Build executable

```
pyinstaller Noise_Floor_Calculator_v1.0.3.spec
```

## Input file format

- `.xlsx` — spreadsheet with frequency and noise data columns
- `.txt` — tab or comma-separated frequency and noise data

## Version

v1.0.3
