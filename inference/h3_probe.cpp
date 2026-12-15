// Bounded numerical test of the actual sd.cpp GGML backend. No CPU scheduler.
#include <ggml.h>
#include <ggml-backend.h>
#include <ggml-alloc.h>
#include <cmath>
#include <cstring>
#include <cstdio>
#include <algorithm>
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    ggml_backend_load_all();
    auto dev=ggml_backend_dev_by_name(argv[1]);
    if(!dev) return 2;
    struct ggml_backend_dev_props props{};
    ggml_backend_dev_get_props(dev,&props);
    if(!props.device_id || strcmp(props.device_id,argv[2]) ||
       (props.type!=GGML_BACKEND_DEVICE_TYPE_GPU && props.type!=GGML_BACKEND_DEVICE_TYPE_IGPU)) return 2;
    auto gpu=ggml_backend_dev_init(dev,nullptr);
    if(!gpu) return 2;
    auto ctx=ggml_init({2<<20,nullptr,true});
    if(!ctx) return 2;
    constexpr int K=64,M=32,N=8;
    auto a=ggml_new_tensor_2d(ctx,GGML_TYPE_F16,K,M);
    auto b=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,K,N);
    auto prod=ggml_mul_mat(ctx,a,b);
    auto prob=ggml_soft_max(ctx,prod);
    if(!ggml_backend_dev_supports_op(dev,prod)||!ggml_backend_dev_supports_op(dev,prob)) return 2;
    auto graph=ggml_new_graph(ctx);
    ggml_build_forward_expand(graph,prob);
    auto buf=ggml_backend_alloc_ctx_tensors(ctx,gpu);
    if(!buf) return 2;
    ggml_fp16_t weights[K*M];
    float x[K*N],logits[M*N],y[M*N];
    for(int i=0;i<K*M;i++) weights[i]=ggml_fp32_to_fp16((i%13-6)/16.f);
    for(int i=0;i<K*N;i++) x[i]=(i%19-9)/16.f;
    ggml_backend_tensor_set(a,weights,0,sizeof(weights));
    ggml_backend_tensor_set(b,x,0,sizeof(x));
    if(ggml_backend_graph_compute(gpu,graph)!=GGML_STATUS_SUCCESS) return 3;
    ggml_backend_tensor_get(prod,logits,0,sizeof(logits));
    ggml_backend_tensor_get(prob,y,0,sizeof(y));
    double worst=0,soft=0;
    for(int n=0;n<N;n++){
        double z[M]={},sum=0;
        for(int m=0;m<M;m++){
            for(int k=0;k<K;k++) z[m]+=ggml_fp16_to_fp32(weights[m*K+k])*x[n*K+k];
            sum+=std::exp(z[m]);
        }
        for(int m=0;m<M;m++){
            int i=n*M+m;
            if(!std::isfinite(logits[i])||!std::isfinite(y[i])) return 4;
            worst=std::max(worst,std::abs(logits[i]-z[m]));
            soft=std::max(soft,std::abs(y[i]-std::exp(z[m])/sum));
        }
    }
    ggml_backend_buffer_free(buf);
    ggml_free(ctx);
    ggml_backend_free(gpu);
    printf("backend=%s pci=%s elements=%d matmul_max_abs=%.9g softmax_max_abs=%.9g\n",argv[1],argv[2],M*N,worst,soft);
    return worst>1e-3 || soft>1e-4;
}
