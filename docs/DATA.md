# CERT r4.2 data audit

The [CMU collection](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) lists r4.2 as file 24856766 and answers as 24857828. Both MD5s matched the catalog. The scan checked the release notes, 24 CSV files, readme and license under r4.2/. The 4,824,287,500-byte archive contained 16,181,487,042 bytes of file payloads. The separate 1,254,678-byte key identifies 70 unique insiders across scenarios 1/2/3 (30/30/10). A missing or mismatched key stops preparation.

| Activity | Rows | Users | Fields following id, date, user, pc |
|---|---:|---:|---|
| HTTP |28,434,423|1,000|url, content|
| Email |2,629,979|1,000|to, cc, bcc, from, size, attachments, content|
| Logon |854,859|1,000|activity|
| File |445,581|264|filename, content|
| Device |405,380|265|activity|

All 32,770,222 events were streamed. IDs, addresses, PC, filenames, activity and content are text. Timestamps use MM/DD/YYYY HH:MM:SS with no zone specified, spanning 2010-01-02 to 2011-05-17. The audit stores sortable date strings as YYYYMM/DDHH:MM:SS. Email size and attachment counts parse as integers. Only cc (1,617,054) and bcc (2,212,977) have empty activity fields. An empty field count cannot detect dropped events. The release notes mention missing logons and disconnects.

Psychometric contains 1,000 rows with employee_name, user_id and five OCEAN scores. Eighteen LDAP snapshots from December 2009 to May 2011 contain employee_name, user_id, email, role, business_unit, functional_unit, department, team and supervisor, with some empty organizational fields. Neither source enters the models. See local data/processed/audit.json for each schema, date range, count and empty field total.

## Prediction contract

At the close of the release, classify whether a user appears in answers/insiders.csv for dataset 4.2. The other 930 users are benchmark negatives. This is retrospective detection. Incident behavior, cessation of activity and employment duration may influence counts. It cannot establish advance warning. Never apply these results to employee decisions.

Features are five event totals, five counts before 07:00 or from 19:00 onward, Connect, Disconnect, Logon, Logoff, total email bytes and attachment count. Absent events count as zero. The fixed hours are a study assumption. The four subtype counts partly duplicate totals. Identifiers only join and split records. There are no label-derived inputs, date-of-incident windows, filenames, contents, personal traits or future-looking rolling statistics. No event after the prediction time is used.

Each stratified seed holds out 200 whole users (14 positives). Fit min–max scaling to the 800 training users, then apply unchanged to test, allowing values outside [0,1]. Training-only positive weight is 744/56. Trusted offline preparation sees all data and writes separate training shards, a pooled baseline and a shared test set. This setup assumes shared training extrema and prevalence. A deployed system would need a separate protocol for those statistics.

IID divides shuffled users per class nearly evenly. Skew draws independent Dirichlet proportions per class with α=0.6 and multinomial counts after reserving one negative per client. In seed 29 one client has 231 negatives and zero positives. Seed 43 has a six-user client. The local manifests preserve membership, feature order, scaler and counts. Keep them private. Reusing a seed and mode regenerates the same folder, so archive local manifests before changing configuration.
