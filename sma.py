import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pip._internal.utils import retry

average_line = []

time_series = [100]

n = 100 #
m = 10 # окно скользящей средней
for i in range(1, n):
    random = np.random.randint(-1, 2)
    ret = time_series[-1] + random
    time_series.append(ret)


# посчитать скользящую среднюю по ряду time_series

for i in range(1, n):
    s = np.mean(time_series[i:i+m])
    average_line.append(s)

#plt.plot(time_series)
#plt.show()

plt.plot(average_line)
plt.plot(time_series)
plt.show()