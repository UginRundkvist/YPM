from random import Random
from statistics import mean


ARRIVAL_RATE = 0.66
RATE_1 = 1.56
RATE_2 = 0.40
RATE_3 = 7.40
RATE_4 = 0.53

A = 1 / 3
AVERAGE_BASE_TIME = 5 * A + 10 * A + 50 * (1 - 2 * A)
T0 = 0.0
T = 100.0
RUNS = 100
SEED = 19


def duration(rng, rate):
    u = rng.random()
    if u < A:
        value = 5
    elif u < 2 * A:
        value = 10
    else:
        value = 50
    return value / (rate * AVERAGE_BASE_TIME)


def simulate(rng):
    arrival = 0.0
    free_1 = free_2 = free_3 = free_4 = 0.0
    idle_times = []
    first_jobs = []
    job_number = 0

    while True:
        job_number += 1
        arrival += duration(rng, ARRIVAL_RATE)

        start_1 = max(arrival, free_1)
        end_1 = start_1 + duration(rng, RATE_1)

        start_2 = max(end_1, free_2)
        if max(free_2, T0) < min(start_2, T0 + T):
            idle_times.append(start_2 - free_2)
        if start_2 >= T0 + T:
            break

        end_2 = start_2 + duration(rng, RATE_2)
        start_last = max(end_2, min(free_3, free_4))
        if free_3 <= start_last:
            device = 3
            departure = start_last + duration(rng, RATE_3)
            free_3 = departure
        else:
            device = 4
            departure = start_last + duration(rng, RATE_4)
            free_4 = departure

        free_1 = start_2
        free_2 = start_last

        if job_number <= 8:
            first_jobs.append((job_number, arrival, start_1, start_2,
                               end_2, start_last, device, departure))

    return idle_times, first_jobs


rng = Random(SEED)
run_means = []
episode_counts = []

for run in range(RUNS):
    idle_times, first_jobs = simulate(rng)
    run_means.append(mean(idle_times))
    episode_counts.append(len(idle_times))

    if run == 0:
        print("Первые заявки в первом прогоне")
        print(" №   Приход   Старт G1  Старт G2   Конец G2  Передача    Куда     Выход")
        for number, arrival, start_1, start_2, end_2, transfer, device, leave in first_jobs:
            print(f"{number:2}  {arrival:7.4f}   {start_1:7.4f}   {start_2:7.4f}"
                  f"    {end_2:7.4f}   {transfer:7.4f}      G{device}   {leave:7.4f}")
        print("Простои G2:", ", ".join(f"{time:.4f}" for time in idle_times))

print(f"Период наблюдения: ({T0:g}, {T0 + T:g})")
print(f"Число прогонов: {RUNS}")
print("Среднее по первым пяти прогонам:",
      ", ".join(f"{value:.4f}" for value in run_means[:5]))
print(f"Число выявленных простоев G2: {sum(episode_counts)}")
print(f"Средняя длительность простоя G2: {mean(run_means):.4f} ед. времени")
