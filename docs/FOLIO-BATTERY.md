# Battery readings on the RG DS Plus

Open **Settings → Folio → Look & sound → Battery**. Highlight the item to see live readings. A still changes the Home indicator. Y explains the values. Current is measured at the battery. A plugged-in device can draw more power than its supply provides.

## What the hardware measures

[Anbernic](https://anbernic.com/products/rg-ds-plus) lists 4,000 mAh and six hours. [Time Extension](https://www.timeextension.com/reviews/anbernic-rg-ds-plus-my-new-favourite-way-to-play-nintendo-ds-games) and [Retro Handhelds](https://retrohandhelds.gg/anbernic-rg-ds-plus-review/) provide context on typical use. These are insufficient to calibrate an individual battery.

The [Plus board description](../buildroot/board/rgds/dts/rk3568-anbernic-rg-ds-plus.dts) instead specifies 4,247 mAh from the vendor board data, a 10 milliohm current sense resistor and an open-circuit voltage table at 20 °C. The second gauge, a CW2015, is explicitly disabled because of a driver conflict. Enabling it alongside the RK817 would require separate hardware testing.

The [RK817 driver](https://github.com/gregkh/linux/blob/v7.2.7/drivers/power/supply/rk817_charger.c) integrates current over time and updates about every eight seconds. See the [Linux power supply units](https://docs.kernel.org/power/power_supply_class.html). Average voltage falls under load and rebounds at rest. Converting that voltage directly to percent would make opening a game look like sudden capacity loss.

[An owner observed a 57% to 59% change](https://github.com/Bananalinux/BananaLinux/issues/224) after returning to the menu. [An upstream change](https://github.com/Bananalinux/BananaLinux/pull/298) documents 21% to 43% across 15 minutes of sleep on a Plus. Folio already carries [kernel corrections](../buildroot/board/rgds/linux-patches/) for boot, sleep, rested voltage and the displayed percentage. A correction can move the measured counter without changing the displayed value by the same amount. Smoothing alone cannot establish accuracy.

Google News indexed Reddit discussions of [battery issues](https://news.google.com/rss/articles/CBMiggFBVV95cUxOSjl6WnpjZkYxZmZWQUpNbjNZWHJhSzNLbGFvd2wyazg2eGszc2Vuc1g3akJYVElFbjNleVJ1OUs0ZkpUZTlWUXpac1JURG9acmRpSWN5VHlCTW5la2EwZzVzTlJVd3AxQmRJeDlpanNiXzVYaW8tZjRiaFdRczZjdFBn?oc=5), [drain](https://news.google.com/rss/articles/CBMiowFBVV95cUxNRG91WkxkUmN4dHE1TEZoc0ZPcEVsazl2TXBULUVVWG8tMFNyS1Z5MXUtUlB5ZmVjblo0cVJseXd4MjFFa3dINkszVFNLc2xDVEZ0a2NfcTVIQ0JJa0NQTldzQ3Y1OHRiU2lpa244M25mVDhyN3hLbUZud2dSdnB1aGl3MjdFS0pmdldvYnRKSEgwenhGa3FLLWt2NDZCT2pnR3d3?oc=5) and [charging and gauge accuracy](https://news.google.com/rss/articles/CBMiogFBVV95cUxNSERFWFA4VUFpN1BwZkpWOXZsZ3JvLU14Y0ZRZEFIX1dUSER6TTlkN21MWlhjSDBJWHFfcjVWMi1fcGltQnBoZzJhc2F4OGR2bTQwNC1HaFh1alpRdnh4MThCMzVvblhZR3VOcmZEMURtZkxuSVNiM09LZzF6bURzUVlic21hQW55SWZuUDZHTGxpSGRBMkM1YUE1VmJFSUVYc2c?oc=5). Only their titles were accessible. The technical decisions above rely on the board data, driver and upstream reports.

## How Folio estimates runtime

- Home keeps the kernel's smoothed percentage. Counter shows remaining and full charge from the driver in mAh. Its full value can be based on the design setting. It does not establish the current health of the battery.
- [The estimator](../ui/src/folio_battery.h) compares the fall in charge with time-weighted battery current over two to three minutes. Both come from the same chip and can share a calibration error. It uses the smaller remaining charge implied by the counter and percentage, divided by the larger observed draw, rounded down to five minutes.
- The estimate needs discharge of at least 50 mA, valid readings and agreement within five percentage points and 20% of mean current. It pauses for unstable load, a cable, low battery, inconsistent data, a capacity change, suspend or a long sampling gap. A dash means missing data. No charging settings, LED rules or shutdown thresholds change.
- The time assumes continued use at a similar load. After leaving a game the load may change enough to restart sampling. Aged cells, temperature, early voltage cutoff and changing brightness can all shorten the real session.

## Validate on a handheld

1. On battery, hold brightness and Wi-Fi steady. Note the percentage, counter, voltage and draw after three minutes on the Battery screen. Record the time. After another 20 minutes at the same load, compare the counter drop with mean draw in mA divided by three. This tests consistency.
2. Repeat under a second load. Change brightness or run a game. Check that the estimate pauses or adapts. Verify a cable suppresses runtime even if the pack still drains. Unplug and check recovery.
3. Sleep for 15 minutes and wake. Check that sleep time did not get counted as active play. Compare readings after two minutes of stable use.
4. For actual accuracy, compare timed sessions at the same load down to a normal low-battery warning on multiple units. Record the forecast, the remaining percentage at the warning and elapsed time. Account for the reserve at the warning. An independent battery-side current meter is needed to validate absolute charge. A USB input meter also includes conversion losses and device power. Never force a deep discharge to calibrate.

Host fixtures cover parsing, missing sensors, counter jumps, sleep and simulated loads. They cannot measure real pack capacity or prove a percentage error bound.
