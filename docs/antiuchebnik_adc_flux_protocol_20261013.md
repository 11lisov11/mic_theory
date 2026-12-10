# Численные условия пилотов АЦП и потока

Фиксация до открытия этих двух сравнений. Родительский протокол:
[первичные симуляции](antiuchebnik_simulation_protocol_20261013.md).

Для каждого сравнения: seed130200-130205 x 3 режима x 4 метода = 72 прогона.
Это та же exploratory когорта, что у опыта ошибок инвертора, а не новое
независимое подтверждение. Результаты этого опыта при выборе чисел и правил
двух пилотов не использовались.

## АЦП

Длительность2.5 s, dt100 us. DC325 V nominal; DC110 V voltage_limited;
DC110 V drift_limited с Lm/leakage mismatch и Rs thermal ramp.
Общий current-only joint10 EKF, FOC80 rad/s speed bandwidth, 0.6 Nm,
ограничение задания и предсказания1.25 A. Общая реконструкция converter drop.
Внешняя физика - сохранённая независимая RK4 модель i_s/psi_r.

Ideal PWM100 us, min-max common-mode. Один и тот же бюджет двух скалярных
измерений фаз за период; пары выбираются только среди доступных нижних
шунтов. Fixed time10 us; adaptive grid10/12.5/15/17.5/20/22.5/25 us.
Guard9.2 us учитывает8 us blanking,2 us aperture и.2 us jitter bound.
Finite aperture здесь ограничивает доступность, но сама модель измерения
точечная; switching ripple, diode recovery и actual deadtime отсутствуют.

Общий voltage scale grid1/.97/.94/.90. Выбор напряжения минимизирует
предсказанную ошибку тока; совместный выбор добавляет trace условной
ковариации текущего измерения с весом1. Пара/момент минимизируют trace R.
Noise: общий по seed Gaussian OU grid во времени,12 us correlation,
независимые фазы; sigma от.01 A доsqrt(.01^2+.04^2) по запасу окна;
2 mA quantization. Интенсивность settling noise - предположение модели.

Joint сравниваем с ОБОИМИ раздельными оптимизациями. Diagnostic screen:
все завершены, MAE<=.95 каждого сравнения, stator copper<=1.01,
средний peak<=1.05, не больше траекторий с peak>1.35 A.
Недоступные измерения считаем отдельно; supervisor stop из-за infeasible
предсказания остаётся явным отказом. Ни один результат не является
проверкой реальных частот/сроков исполнения или полной коммутационной модели.

## Поток

Длительность3 s, dt100 us. Одна фазово-инвариантная энергетическая модель
с (actual,assumed) saturation:(0,0),(.2,.2),(.35,.15). Actual Rs/Rr/J/B
имеют общий случайный разброс +/-5%; не передаются controller/observer.
Шум alpha/beta10/30 mA с корреляцией.4, квантование2 mA.
Load:0 до.8 s;.04 Nm до1.2 s;.32 Nm до2 s;.06 Nm далее; общий
seed scale.9-1.1. Speed ramp150 rad/s. Приоры насыщения настроены по
объявленным режимам модели и одинаковы для сравниваемых методов.

Все варианты имеют один nonlinear current-only flux EKF6, FOC80 rad/s,
0.6 Nm/1.25 A reference/325 V. Steady ir=0 constitutive inverse задаёт
одинаковую saturation-aware связь flux/id для всех вариантов.
Constant flux.35 Wb; analytic minimum-current targetsqrt(2|T_hat|Lr/3p)
в диапазоне.08-.40 Wb, оценка torque из speed PI и estimated load.
Fixed slew.5 и2 Wb/s. Candidate slew=min(2,.05+(.2+.8*c)*|target-flux_hat|/(3Tr)),
c=clip(1-trace(P_psi)/max(flux_hat,.03)^2,0,1). Target применяется после.25 s.
Сохраняем только доступную причинную оценку, без настоящего момента/потока.

Для этой энергетической гипотезы отдельный primary diagnostic screen:
total stator+rotor copper<=.95 обоих fixed-slew сравнений, tracking MAE<=1.05,
средний peak<=1.05, без новых превышений1.35 A, все прогоны завершены.
Это уточнение primary energy endpoint для гипотезы2, а не изменение
speed screen опыта инвертора. При провале не меняем веса/ограничения.
Потери в стали и ключах не учитываются, полный КПД не вычисляем.

На старом seed108200 до пилота проверяем полные траектории linear и
saturation_mismatch: физические substeps2 vs4 при одинаковых controller,
observer и noise; относительные различия MAE/peak/total copper<=1%.
Состав модели общий для predictor/plant; это проверка численного шага,
а не независимая проверка физики насыщения.
