PYTHON ?= python3

.PHONY: all data clean-data db queries charts model exports notebook

all: data clean-data db queries charts model exports notebook

data:
	$(PYTHON) src/generate_data.py

clean-data:
	$(PYTHON) src/clean.py

db:
	$(PYTHON) src/build_db.py

queries:
	$(PYTHON) src/run_queries.py

charts:
	$(PYTHON) src/charts.py

model:
	$(PYTHON) src/churn_model.py

exports:
	$(PYTHON) src/export_powerbi.py

notebook:
	$(PYTHON) -m nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb
