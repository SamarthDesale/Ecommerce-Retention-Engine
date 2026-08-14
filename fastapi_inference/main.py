from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import joblib
import pandas as pd
import numpy as np
from typing import List, Optional
import os

app = FastAPI(
    title="E-commerce Retention Engine",
    description="Machine Learning Microservice for Churn Prediction",
    version="2.0.0"
)

# CORS so the Flask dashboard can poll health from the browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load the model on startup
model_path = os.path.join(os.path.dirname(__file__), 'model', 'random_forest_churn_model.pkl')
model = None
model_features = ['Tenure', 'CashbackAmount', 'Complain']
predictions_served = 0

try:
    model = joblib.load(model_path)
    print(f"[OK] Model loaded successfully from {model_path}")
except Exception as e:
    print(f"[ERROR] Error loading model: {e}")


class CustomerData(BaseModel):
    customer_id: str
    Tenure: float = Field(..., description="Customer tenure in months")
    CashbackAmount: float = Field(..., description="Average cashback amount")
    Complain: float = Field(..., description="Number of complaints or 1/0 boolean")


class PredictionResponse(BaseModel):
    customer_id: str
    churn_probability: float
    risk_level: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_path: str
    features: List[str]
    predictions_served: int
    version: str


class StatsResponse(BaseModel):
    model_type: str
    features: List[str]
    version: str
    status: str


def get_risk_level(probability: float) -> str:
    if probability >= 0.75:
        return "critical"
    elif probability >= 0.5:
        return "high"
    elif probability >= 0.25:
        return "medium"
    else:
        return "low"


@app.post("/predict", response_model=List[PredictionResponse])
async def predict_churn(customers: List[CustomerData]):
    global predictions_served

    if not model:
        raise HTTPException(status_code=503, detail="Model is not loaded. Check server logs.")

    if not customers:
        return []

    # Convert to dataframe for the model
    df = pd.DataFrame([c.model_dump() for c in customers])

    # Model expects specific features
    X = df[model_features]

    try:
        # Get probability of churn (class 1)
        probabilities = model.predict_proba(X)[:, 1]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

    predictions_served += len(customers)

    results = []
    for customer, prob in zip(customers, probabilities):
        results.append(PredictionResponse(
            customer_id=customer.customer_id,
            churn_probability=float(prob),
            risk_level=get_risk_level(float(prob))
        ))

    return results


@app.get("/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="healthy" if model else "degraded",
        model_loaded=model is not None,
        model_path=model_path,
        features=model_features,
        predictions_served=predictions_served,
        version="2.0.0"
    )


@app.get("/stats", response_model=StatsResponse)
def get_stats():
    model_type = "Unknown"
    if model:
        model_type = type(model).__name__
    return StatsResponse(
        model_type=model_type,
        features=model_features,
        version="2.0.0",
        status="healthy" if model else "degraded"
    )
