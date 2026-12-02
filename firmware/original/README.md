# Physical board originals

Store backups in separate board-labelled directories. Keep a second independently
protected copy, including each raw read and its digest. The backup command
validates three files and makes its copy read-only. Use offline or write-once
storage for true immutability. A filename or an equal digest across cloned files
cannot establish physically independent reads.
