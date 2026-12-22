def exact_mm(a,b):
    import torch
    # 512 * 128**2 < 2**24. Each partial sum is exactly representable.
    out=torch.zeros((a.size(0),b.size(1)),dtype=torch.int32,device=a.device)
    for k in range(0,a.size(1),512):
        out.add_((a[:,k:k+512].float() @ b[k:k+512].float()).int())
    return out
