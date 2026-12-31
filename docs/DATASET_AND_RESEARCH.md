# Dataset and methodology

Each row represents a synthetic five-minute observation window. The four event sources are linux-auth, web, endpoint and network. Hosts are fictional lab identifiers. The label is binary (0 normal, 1 anomalous); four simulated anomaly scenarios change authentication failures, request/error bursts, outbound transfer volume, or privilege change counts. Source, host, text and window ID are not used as numerical classifier inputs. Event text is produced from observable features only, without the label.

## CSV schema
Required ingestion columns:
- timestamp: ISO-8601 datetime (prefer UTC offset)
- source: source category
- host: de-identified host identifier
- message: short observation summary
- requests: count of requests in 5 minutes
- failed_logins: count of authentication failures in that window
- distinct_ips: number of observed source identities
- bytes_out_kb: outbound volume in KB
- error_rate: fraction of errors (0–1)
- privilege_changes: number of privilege changes
- hour: hour of day (0–23)

Training/test additionally require label (0/1). Data generator includes window_id as metadata. For actual telemetry, aggregate logs to this schema and document the unit/window definition. Do not upload secrets, personal data or untrusted executable/model files. The automatic importer ignores labels, even if the CSV contains them.

## Research proposal
Question: Does a feedback-enabled incident-memory workflow make reviewed anomaly investigations more useful than standalone anomaly detection?

The baseline is Isolation Forest; supervised and hybrid models are compared on the same independent holdout. To evaluate memory, recruit consenting reviewers or use independently adjudicated synthetic incident windows, record retrieval relevance and review time, and compare with an interface that hides memory. For feedback, prepare a separate labelled development set disjoint from holdout, capture baseline before retraining, and compare against a final untouched evaluation set. Never use holdout errors to tune the model then report them as independent. The included UI provides feedback and retraining, but the benefit of memory to human analysts has **not** been established by an experiment.

Reproducible baseline metrics in benchmark_metrics.json are measured on 800 independent synthetic rows. The hybrid OR rule is deployed for initial predictions and is not necessarily the best model on other datasets. The raw isolation score may be negative or positive; positive flags an outlier. RF probability is not a calibrated incident-risk estimate. The hybrid PR/ROC scores use max(RF probability, sigmoid(isolation score)); this is a ranking heuristic rather than calibrated probability.

For a real benchmark consider LogHub HDFS/BGL or authorized organizational logs; obtain data from its official repository, comply with its license, create dataset-specific window aggregation and label mapping, and maintain a host/time-disjoint train/test split. A dataset-specific parser is not shipped. The generated dataset is freely reusable with the project.
