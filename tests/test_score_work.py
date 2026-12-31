"""Test decimal conversion, cached scores and display sampling."""
from types import SimpleNamespace
from score_work import digit_work, ScoreWork

for n in range(65000):
    assert digit_work(n) == (len(str(n)), sum(map(int, str(n)[:-1])))
cars = [SimpleNamespace(progress=21, laps=1) for _ in range(4)]
job = ScoreWork()
job.update(32, 1, cars)
assert job.fields == 'BRYG' and job.digits == 16 and job.loops == 40
job.update(64, 1, cars)
assert not job.fields and not job.late
job.update(80, 1, cars)
job.update(96, 1, cars)
assert job.fields == 'B'
for car in cars:
    car.progress += 1
job.update(192, 2, cars)
assert job.fields == 'BG' and job.late
job.update(224, 2, cars)
assert job.fields == '' and not job.late
job.update(0, 2, cars)
assert job.fields == 'RY'
print('Decimal loop, leader, cache, prompt and wrap tests passed.')
