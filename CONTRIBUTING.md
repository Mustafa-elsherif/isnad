# Contributing

```bash
pip install -e ".[api,mcp,dev]"
pytest
ruff check . && ruff format --check .
```

To change ranking or reading, download the data and retrain:

```bash
python scripts/prepare_data.py
python scripts/train.py      # about 4 minutes on two CPU cores
python scripts/evaluate.py   # about 3 minutes
```

Decide on the **development** score only. The test score is reported whichever way it moves.
