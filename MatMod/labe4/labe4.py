from math import log, pi, sqrt
from random import Random

import numpy as np
from matplotlib.figure import Figure
from scipy.optimize import brentq
from scipy.stats import chi2, norm


MAT_OZHIDANIE = 9
STAND_OTKLONENIE = 2
OTREZKI = 24
OBYOM_VYBORKI = 18
CHISLO_STOLBTSOV = 23
ZERNO = 42


def nayti_uzly():
    veroyatnosti = np.arange(1, OTREZKI) / OTREZKI
    vnutr_uzly = norm.ppf(veroyatnosti)
    posledniy_uzel = vnutr_uzly[-1]
    hvost = 1 / OTREZKI

    # Уравниваем два наибольших отклонения в правом хвосте.
    def raznost_oshibok(naklon):
        maksimum = sqrt(-2 * log(naklon * sqrt(2 * pi)))
        krayniy_uzel = posledniy_uzel + hvost / naklon
        pryamaya = 1 - hvost + naklon * (maksimum - posledniy_uzel)
        return norm.cdf(maksimum) - pryamaya - norm.sf(krayniy_uzel)

    naklon = brentq(raznost_oshibok, 1e-12, norm.pdf(posledniy_uzel))
    krayniy_uzel = posledniy_uzel + hvost / naklon

    # Левый край находим по симметрии.
    return np.array([-krayniy_uzel, *vnutr_uzly, krayniy_uzel])


def sozdat_vyborku(uzly):
    generator = Random(ZERNO)
    vyborka = []

    for _ in range(OBYOM_VYBORKI):
        pozitsiya = OTREZKI * generator.random()
        indeks = int(pozitsiya)
        dolya = pozitsiya - indeks

        stand_znachenie = uzly[indeks] + (uzly[indeks + 1] - uzly[indeks]) * dolya
        vyborka.append(MAT_OZHIDANIE + STAND_OTKLONENIE * stand_znachenie)

    return np.array(vyborka)


def otsenit_harakteristiki(vyborka):
    obyom = len(vyborka)
    srednee = np.mean(vyborka)
    otkloneniya = vyborka - srednee
    dispersiya = np.sum(otkloneniya**2) / (obyom - 1)
    moment_3 = np.mean(otkloneniya**3)
    moment_4 = np.mean(otkloneniya**4)

    # Поправки к моментам по формулам (15) и (16) методички.
    ispr_moment_3 = obyom**2 * moment_3 / ((obyom - 1) * (obyom - 2))
    znamenatel = (obyom - 1) * (obyom**2 - 3 * obyom + 3)
    ispr_moment_4 = (
        obyom**3 * moment_4 - obyom**2 * dispersiya**2 / (obyom - 1)
    ) / znamenatel

    asimmetriya = ispr_moment_3 / dispersiya**1.5
    ekstsess = ispr_moment_4 / dispersiya**2 - 3

    return srednee, dispersiya, asimmetriya, ekstsess


uzly = nayti_uzly()
vyborka = sozdat_vyborku(uzly)
otsenki = otsenit_harakteristiki(vyborka)
raspredelenie = norm(loc=MAT_OZHIDANIE, scale=STAND_OTKLONENIE)

# Критерий Пирсона. Три интервала с вероятностью 1/3 каждый.
granitsy_testa = [
    -np.inf,
    MAT_OZHIDANIE + STAND_OTKLONENIE * uzly[8],
    MAT_OZHIDANIE + STAND_OTKLONENIE * uzly[16],
    np.inf,
]
nablyudaemye, _ = np.histogram(vyborka, bins=granitsy_testa)
ozhidaemye = OBYOM_VYBORKI / 3
statistika = np.sum((nablyudaemye - ozhidaemye)**2 / ozhidaemye)
stepeni_svobody = len(nablyudaemye) - 1
p_znachenie = chi2.sf(statistika, stepeni_svobody)

# Гистограмма и теоретическая нормальная плотность.
risunok = Figure(figsize=(9, 5), layout="constrained")
osi = risunok.subplots()
osi.hist(
    vyborka,
    bins=CHISLO_STOLBTSOV,
    density=True,
    color="#6fa8cc",
    edgecolor="white",
    label="Выборка",
)

tochki = np.linspace(vyborka.min(), vyborka.max(), 400)
osi.plot(
    tochki,
    raspredelenie.pdf(tochki),
    color="#a23b28",
    label="Нормальная плотность",
)
osi.set(title="Метод обратной функции. Вариант 19", xlabel="x", ylabel="Плотность")
osi.legend()

imya_fayla = "lab4_variant19_histogram.png"
risunok.savefig(imya_fayla, dpi=160)

print(
    f"Вариант 19: μ = {MAT_OZHIDANIE}, σ = {STAND_OTKLONENIE}, "
    f"n = {OTREZKI}, N = {OBYOM_VYBORKI}, K = {CHISLO_STOLBTSOV}"
)
print(f"Крайние узлы: {uzly[0]:.6f}, {uzly[-1]:.6f}")
print(f"Первое наблюдение: {vyborka[0]:.6f}")
print(f"Границы выборки: {vyborka.min():.6f}, {vyborka.max():.6f}")

print(f"\n{'Характеристика':<25}{'Точное':>12}{'Оценка':>12}")
nazvaniya = ("Математическое ожидание", "Дисперсия", "Асимметрия", "Эксцесс")
for nazvanie, tochnoe, otsenka in zip(
    nazvaniya, (MAT_OZHIDANIE, STAND_OTKLONENIE**2, 0, 0), otsenki
):
    print(f"{nazvanie:<25}{tochnoe:>12.4f}{otsenka:>12.4f}")

print(f"\nГраницы критерия Пирсона: {granitsy_testa[1]:.6f}, {granitsy_testa[2]:.6f}")
print(
    f"Наблюдаемые частоты: {nablyudaemye.tolist()}, "
    f"ожидаемые: {ozhidaemye:g} в каждом интервале"
)
print(f"χ² = {statistika:.4f}, степеней свободы = {stepeni_svobody}, p ≈ {p_znachenie:.6f}")

if p_znachenie < 0.05:
    print("При α = 0.05 гипотеза о нормальном законе отвергается.")
else:
    print("При α = 0.05 оснований отвергнуть гипотезу о нормальном законе нет.")

print(f"Гистограмма сохранена в {imya_fayla}")