import numpy as np

def get_log_binning(data, bins_per_decade):
    np_data = data.to_numpy()
    lo, hi = np_data.min(), np_data.max()
    n_bins = int(np.ceil(np.log10(hi / lo) * bins_per_decade))
    left_edges = np.logspace(np.log10(lo), np.log10(hi), n_bins + 1)
    widths = [left_edges[i + 1] - left_edges[i] for i in range(len(left_edges)-1)]
    centers = [(left_edges[i] + left_edges[i+1])/2 for i in range(len(left_edges)-1)]

    counts = [0] * (len(left_edges) - 1)
    densities = [0] * (len(left_edges) - 1)
    for entry in data:
        for i in range(len(left_edges) - 1):
            if left_edges[i] <= entry < left_edges[i + 1]:
                counts[i] += (1/widths[i])
                densities[i] += (1 / (widths[i] * len(np_data)))

            elif i == len(left_edges) - 2 and entry == left_edges[i + 1]:
                counts[i] += (1 / widths[i])
                densities[i] += 1 / (widths[i] * len(np_data))
                break

    # For Regression: x = centers, y = counts
    return left_edges, centers, widths, counts, densities

def get_log_binning_from_distr(degrees: np.ndarray, freqs: np.ndarray, b: float=2.0):
    lo, hi = degrees.min(), degrees.max()
    left_edges = [float(lo)]
    while left_edges[-1] <= degrees.max():
        left_edges.append(left_edges[-1] * b)

    widths = [left_edges[i + 1] - left_edges[i] for i in range(len(left_edges) - 1)]
    centers = [np.sqrt(left_edges[i] * left_edges[i + 1]) for i in range(len(left_edges) - 1)]
    densities = [0.0] * (len(left_edges) - 1)

    for k, prob in zip(degrees, freqs):
        for i in range(len(left_edges) - 1):
            if left_edges[i] <= k < left_edges[i + 1]:
                densities[i] += prob / widths[i]
                break
    # For Regression: x = centers, y = densities
    return np.array(left_edges), np.array(centers), np.array(widths), np.array(densities)


def get_survival_function(data):
    sorted_data = np.sort(data)
    survivors_pct = []
    n_samples = len(sorted_data)
    last_idx = 0
    for i in range(n_samples):
        while last_idx < n_samples and sorted_data[last_idx] < i:
            last_idx += 1
        survivors_pct.append((n_samples - last_idx) / n_samples)

    x_axis = list(range(n_samples))
    while survivors_pct and survivors_pct[-1] == 0:
        survivors_pct.pop()
        x_axis.pop()
    x_axis_no0 = x_axis[1:]
    survivors_pct = survivors_pct[1:]

    return x_axis_no0, survivors_pct


def get_regression_in_loglog(x,y):
    x_log = np.log10(x)
    y_log = np.log10(y)
    X = np.column_stack([np.ones(len(x_log)), x_log])  # Adds intercept
    alpha = np.linalg.inv(X.T @ X) @ X.T @ y_log
    q, m = alpha[0], alpha[1]
    return q,m

def get_mle_in_loglog(data):
    x_min = int(min(data))
    n = len(data)
    log_sum = 0
    for i in range(n):
        log_sum += np.log(data[i] / x_min)
    alpha_mle = 1 + n / log_sum
    return alpha_mle

def estimate_values_with_mle(x_axis, alpha_mle, x_min):
    estimated_values = []
    for i in range(len(x_axis)):
        estimate = ((alpha_mle - 1) / x_min) * (x_axis[i] / x_min) ** (-alpha_mle)
        estimated_values.append(estimate)
    return estimated_values
