import numpy as np

def mase(actual, fc, train, m=52):
    scale = np.mean(np.abs(train[m:] - train[:-m])); return float(np.mean(np.abs(actual - fc)) / scale)

def smape(actual, fc):
    return float(np.mean(2 * np.abs(actual - fc) / (np.abs(actual) + np.abs(fc))))

def coverage(actual, lo, hi):
    return float(np.mean((actual >= lo) & (actual <= hi)))

def width(lo, hi, actual):
    return float(np.mean((hi - lo) / actual))
