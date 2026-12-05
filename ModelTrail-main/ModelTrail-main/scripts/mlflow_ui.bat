@echo off
echo Starting MLflow UI on localhost:5000...
echo Make sure your python environment is activated.
echo Tracking URI: sqlite:///mlflow.db
mlflow server --backend-store-uri sqlite:///mlflow.db
