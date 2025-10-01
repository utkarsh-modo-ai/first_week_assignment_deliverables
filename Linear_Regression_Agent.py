from sklearn.linear_model import LinearRegression
import numpy as np

X=np.array([1,2,3,4])
Y=np.array([100,150,200,250])
model=LinearRegression().fit(X.reshape(-1,1),Y)

print("Predicted Q5:", model.predict([[5]])[0])
