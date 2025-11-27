import pandas as pd

df = pd.read_csv("ACCOUNTINGEVENT.csv")

print(df.isnull().sum())
print(df[df.isnull().any(axis=1)])
