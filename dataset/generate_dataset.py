
import pandas as pd
import numpy as np

np.random.seed(42)

n = 1000

data = {
    "Component_ID": [f"C{i:04d}" for i in range(1, n + 1)],
    "Temperature": np.random.normal(50, 5, n),
    "Voltage": np.random.normal(5, 0.3, n),
    "Current": np.random.normal(1.5, 0.2, n),
    "Test_Duration": np.random.randint(10, 200, n)
}

df = pd.DataFrame(data)

# Introduce abnormal component readings
anomaly_indices = np.random.choice(n, 100, replace=False)

df.loc[anomaly_indices, "Temperature"] = np.random.uniform(85, 120, 100)
df.loc[anomaly_indices, "Voltage"] = np.random.uniform(7, 10, 100)
df.loc[anomaly_indices, "Current"] = np.random.uniform(3, 5, 100)

df["Actual_Status"] = "Normal"
df.loc[anomaly_indices, "Actual_Status"] = "Anomaly"

df.to_csv("dataset/burn_in_data.csv", index=False)

print("Dataset generated successfully!")
print("Total components:", len(df))
print("Normal components:", (df["Actual_Status"] == "Normal").sum())
print("Anomalies:", (df["Actual_Status"] == "Anomaly").sum())
print(df.head())
