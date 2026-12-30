# Five independent companies · simulation v1

Each CSV is a separate artificial employer. No records come from CERT, the departmental simulation or real businesses. The same schema supports parallel local fitting. These files power the default dashboard.

| Fictional client | Industry | Employees | Active days | Positive test days |
|---|---|---:|---:|---:|
| [Aster](Aster.csv) | Healthcare |116|33,059|31|
| [Birch](Birch.csv) | Finance |82|20,216|16|
| [Cobalt](Cobalt.csv) | Software |94|24,203|32|
| [Drift](Drift.csv) | Logistics |158|46,727|83|
| [Elm](Elm.csv) | Consulting |56|13,818|14|

[Split counts](counts.csv) · [Generator](../../src/companies/generate.py) · [Results](../../results/24_companies/README.md)

## Construction

The generator uses seed 240601 and stable company stream IDs 11, 23, 37, 43 and 59. Five child streams per company govern workforce, attendance, latent incidents, workflow and recorded activity. Each company has distinct staffing, workloads, weekend attendance, technical-role mix, partner traffic, incident hazards and legitimate batch rates. Finance has extra month-end load.

The unit is one employee at the close of an active day in 2025. When no incident is active, the employer's hazard starts a campaign lasting one to four active days. Technical role affects the scenario mix. This latent state defines ground truth before logs are simulated. Ordinary bulk jobs use the same transfer, mail and administrative channels. Operation intensity and the likelihood of scheduled work differ by intent. Some legitimate operations are unscheduled and some misuse occurs during scheduled work. Consequently these are assumed associations, not evidence that the same signals will work in production. No threshold or model output determines labels.

## Columns

- company, user and date identify a local history. No identifier is a predictor. split marks Jan–Aug training, Sep–Oct validation and Nov–Dec test. Employees can recur.
- file, http, device, logon and email count activity. Their _offhours columns count the subset outside working hours. Logon and Logoff count paired sessions. Connect and Disconnect count paired removable-media events. mail_bytes and attachments describe mail volume. Preserve header case when reading logon and Logon.
- restricted_files, external_messages, new_destinations and unmanaged_mounts count subsets of file events, emails, external messages and mounts. Destination novelty is a simulated indicator per message, without actual destination addresses. new_device and change_ticket are binary observations. permission_failures counts rejected operations. A recorded ticket does not establish authorization.
- scenario is 0 for benign, 1 for copy misuse, 2 for mail misuse and 3 for administrative misuse. label is 1 for any active incident. Both fields are excluded from predictors.

The second draw uses seed 240602 with the same company profiles and fresh employees. Alias strings restart in each draw. Histories are rebuilt independently. Do not join the two populations by alias. The replica evaluates fixed models without fitting on its earlier records.

Run from the repository root in the project environment. Choose a new path for each regeneration.

```sh
python -m src.companies.generate --folder /tmp/companies-v1-copy
```
