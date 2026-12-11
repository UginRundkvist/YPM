from math import exp, fsum, log, pi, sqrt
from pathlib import Path
from random import Random

import numpy as np
from matplotlib.figure import Figure
from scipy.stats import chi2, norm


MU = 9
SIGMA = 2
SAMPLE_SIZE = 1800
BINS = 23
SEED = 42
ALPHA = 0.05


def generate_sample():
    rng = Random(SEED)
    sample = []
    attempts = 0

    while len(sample) < SAMPLE_SIZE:
        r1 = rng.random()
        if r1 == 0:
            continue
        r2 = rng.random()
        attempts += 1

        if r1 <= 1 / 3:
            z = -0.5 + log(3 * r1)
        elif r1 <= 2 / 3:
            z = 3 * r1 - 1.5
        else:
            z = 0.5 - log(3 * (1 - r1))

        ratio = exp(-z**2 / 2 + max(0, abs(z) - 0.5))
        if r2 <= ratio:
            sample.append(MU + SIGMA * z)

    return sample, attempts


def estimate_statistics(sample):
    size = len(sample)
    mean = fsum(sample) / size
    deviations = [value - mean for value in sample]
    variance = fsum(d**2 for d in deviations) / (size - 1)
    m3 = fsum(d**3 for d in deviations) / size
    m4 = fsum(d**4 for d in deviations) / size

    corrected_m3 = size**2 * m3 / ((size - 1) * (size - 2))
    denominator = (size - 1) * (size**2 - 3 * size + 3)
    corrected_m4 = (size**3 * m4 - size**2 * variance**2 / (size - 1)) / denominator
    skewness = corrected_m3 / variance**1.5
    excess = corrected_m4 / variance**2 - 3
    return mean, variance, skewness, excess


sample, attempts = generate_sample()
distribution = norm(loc=MU, scale=SIGMA)
counts, edges = np.histogram(sample, bins=BINS)
widths = np.diff(edges)
heights = counts / (SAMPLE_SIZE * widths)

figure = Figure(figsize=(9, 5), layout="constrained")
axes = figure.subplots()
axes.bar(edges[:-1], heights, width=widths, align="edge",
         color="#6fa8cc", edgecolor="white", label="Выборка")
x = np.linspace(edges[0], edges[-1], 401)
axes.plot(x, distribution.pdf(x), color="#a23b28", linewidth=2,
          label="Теоретическая нормальная плотность")
axes.set(title="Метод исключения. Вариант 19", xlabel="x", ylabel="Плотность")
axes.legend()
output = Path(__file__).with_name("lab6_variant19_histogram.png")
figure.savefig(output, dpi=160)

cdf = [0.0, *distribution.cdf(edges[1:-1]), 1.0]
expected = SAMPLE_SIZE * np.diff(cdf)

groups = []
observed_sum = 0
expected_sum = 0.0
for observed, expected_count in zip(counts, expected):
    observed_sum += observed
    expected_sum += expected_count
    if expected_sum >= 5:
        groups.append((observed_sum, expected_sum))
        observed_sum = 0
        expected_sum = 0.0

if expected_sum > 0:
    observed, expected_count = groups[-1]
    groups[-1] = (observed + observed_sum, expected_count + expected_sum)

statistic = fsum((observed - expected_count)**2 / expected_count
                 for observed, expected_count in groups)
degrees_of_freedom = len(groups) - 1
p_value = chi2.sf(statistic, degrees_of_freedom)

print(f"Вариант 19. μ = {MU}, σ = {SIGMA}, N = {SAMPLE_SIZE}, K = {BINS}")
print(f"Попыток: {attempts}, отброшено: {attempts - SAMPLE_SIZE}")
print(f"Доля принятия: {SAMPLE_SIZE / attempts:.4%}")
print(f"Теоретическая вероятность принятия: {sqrt(2 * pi) / 3:.4%}")

print(f"\n{'Характеристика':<24} {'Точное':>12} {'Оценка':>12}")
names = ("Математическое ожидание", "Дисперсия", "Асимметрия", "Эксцесс")
theoretical = (MU, SIGMA**2, 0, 0)
for name, exact, estimate in zip(names, theoretical, estimate_statistics(sample)):
    print(f"{name:<24} {exact:>12.4f} {estimate:>12.4f}")

print(f"\nГраницы гистограммы: {edges[0]:.4f} и {edges[-1]:.4f}, h = {widths[0]:.4f}")
print(f"Критерий Пирсона: χ² = {statistic:.4f}, групп = {len(groups)}, "
      f"степеней свободы = {degrees_of_freedom}")
print(f"p-значение: {p_value:.6f}")
if p_value < ALPHA:
    print("При α = 0,05 гипотеза о согласии с заданным нормальным законом отвергается.")
else:
    print("При α = 0,05 оснований отвергнуть гипотезу о согласии нет.")
print(f"Гистограмма сохранена: {output}")
