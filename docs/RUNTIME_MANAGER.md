# Runtime manager

```sh
python3 -m compute.runtime discover
python3 -m compute.runtime select --runtime auto
python3 -m compute.runtime select --runtime cpu --allow-cpu
python3 -m compute.runtime select --runtime hip --pci ACTUAL_BDF --experimental
```

Inventory reads existing sysfs/library/package observations. It does not import
PyTorch or execute GPU kernels. Architecture inferred from a PCI ID is labeled
PCI_ID_INFERENCE. API versions, native code-object coverage and numerical
execution remain separate collector evidence. Missing metadata remains null.

On Windows the existing native DXGI collector can be selected explicitly:

```powershell
python -m compute.runtime select --dxgi-binary COLLECTOR.exe --binary-sha256 SHA256 --runtime directml --luid ACTUAL_LUID --experimental
```

No fictional PCI address is assigned to a DXGI LUID. LUIDs are session identities
and need contemporaneous physical-board binding. A software adapter is rejected.
Imported reports and self-claimed production_eligible flags cannot admit a GPU.
No GPU runtime is a production default yet. CPU fallback is opt-in and explicit.
