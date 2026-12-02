# Voltage control

The parser exposes VDDC lookup entries, per-state dependency indices, AVFS
fields, boot rail requests and ATOM voltage-object modes. Requested voltage
and a measured rail are distinct. Legacy OverDrive per-state controls must
be assessed separately from curve commands documented for Vega20 and later.
No arbitrary curve, offset, voltage or feature-mask write is implemented.
Compare raw reported hwmon voltage with the identified sensor and workload.
