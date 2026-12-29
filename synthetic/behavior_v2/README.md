# Day-end behavioural features · version 2

[Original files and generator](../departments/README.md) · [Implementation](../../src/bulk/features.py) · [Row counts and SHA-256](../../results/21_bulk/views.csv) · [Results](../../results/21_bulk/README.md)

[HR](HR.csv.gz) · [Finance](Finance.csv.gz) · [IT](IT.csv.gz) · [Operations](Operations.csv.gz) · [Sales](Sales.csv.gz)

These gzip CSVs are derived representations of the same 133,716 days. Each file contains two join keys (user and date) and 49 numeric inputs. Join one-to-one within the same department to recover the original labels for evaluation. Exclude keys, label, scenario and any audit-only fields from predictors. The experiments built the features directly from the originals. The exporter verified exact float32 equality after reading these files back.

* The 12 peer columns comprise eight count deviations from the prior department mean divided by the square root of one plus that mean, and four prior levels (late share, USB mounts, email, files). Only dates strictly before today contribute to the reference.
* The personal mean uses the employee's past sums and eight pseudo-observations at the past departmental mean. Adjust expected file and USB volume using current web and mail load, mail using web and file load, web and sessions using mail, attachments using mail count and off-hours activity using total volume. Logon excludes the initial session.
* The 37 other columns include differences from expectation, twice the square-root change with a 3/8 offset, late share and changes in file volume, USB use and off-hours activity. For sequences we standardize residuals using previous local days, clipping historical residuals to plus or minus three for moment estimates only. Channel pairs combine file and USB, mail and attachments, or web and sessions with late activity. Each contributes a joint minimum, level, repeated level, change and previous two levels summed. Three peak measures summarize the channels. Missing lag values use zero.
* No destination, approval, ticket or entitlement exists in the original data. Generating one from the known incident or bulk class would disclose hidden information. Collect independently recorded, time-stamped context before evaluating those variables.

The compact model uses all 49 columns. Peer adds just the first 12 to the original 111. Combined uses 160. Version 2 is an experimental input view and supplies no new independent observations.
