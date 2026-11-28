# netsec-monkeys branding

| File | Size | Use |
|---|---|---|
| `netsec-monkeys-logo.png` | 512x512 | Master: shield and wordmark |
| `netsec-monkeys-mark.jpg` | 128x128 | Shield only, for small spaces |
| `../../src/panos_toolbox/common/assets/netsec-monkeys-logo.jpg` | 192x192 | Embedded in the HTML reports |

The report copy lives inside the package so that it is available after a `pip install`. To change
the logo in the reports, replace that file (JPEG, square, keep it small: it is inlined as base64
in every report).
