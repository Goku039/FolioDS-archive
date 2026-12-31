# RG DS Plus diagnostics

In **Settings → Folio → Device → Recovery**, go to page two. Both tools work offline. No account or network connection is needed.

- **Run diagnostics** writes `banana/logs/folio-report.txt` on TF1. It checks TF1 free space and report writing, the TF2 mount, controls service, wireless link, display and audio endpoints, available memory, and the presence of both DS engines. It includes launcher draw times, counts of DS sessions and abnormal exits since launcher startup, and current power readings. Run it after playing to capture session counts. A disconnected radio, missing sensor or a virtual display can report unknown or zero. The checks cannot confirm audible sound or correct screen output.
- **Battery log** writes an initial reading to `banana/logs/folio-battery.csv`, then samples once a minute while awake, including during games. Select it again to stop. Logging defaults to off on launcher restart. Stop before copying the file. A missing gauge, unsafe file, low space or write failure stops recording. The file stops growing at 1 MiB. Move it to a PC to start a new log. Keep at least 32 MiB free on TF1.

Use the handheld normally. Include a stretch on battery, a lid close and reopen, and a charging period if convenient. There is no need to run the battery flat. Logging never adjusts charge estimates or shutdown limits.

## Reading a log

A start flag of 1 begins a new session. Boot and awake times are elapsed seconds. Their difference tracks time suspended. Voltage, signed current, charge and full capacity are in microvolts, microamps and microamp-hours. Negative current indicates discharge. Cable presence is recorded separately because gauge status can lag. Backlight levels are percentages of the two configured outputs in sysfs name order. CPU usage is averaged since the previous sample. The game flag indicates that a game process marker exists. Empty fields indicate unavailable data.

Reports contain no game names, account details, network addresses or wall-clock timestamps. Review the two files before sharing. Other files in the logs folder can contain private information.
