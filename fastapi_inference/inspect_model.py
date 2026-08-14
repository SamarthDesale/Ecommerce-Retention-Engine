import joblib
import warnings

warnings.filterwarnings('ignore')

model = joblib.load('d:/ecommerce-retention-engine/fastapi_inference/model/random_forest_churn_model.pkl')
try:
    print("Features expected by the model:")
    print(model.feature_names_in_)
except Exception as e:
    print(f"Could not extract feature names: {e}")
