#pragma once
#include <string>
#include <stdexcept>
// Exact deterministic CPU references for the fixed float32 RCCL input pattern.
inline float source_value(int rank,size_t element){return static_cast<float>(rank*100+element%17);}
inline float reference(const std::string& op,int rank,size_t i,int ranks,size_t count){
    if(op=="all_reduce")return static_cast<float>(100*ranks*(ranks-1)/2+ranks*(i%17));
    if(op=="reduce_scatter")return static_cast<float>(100*ranks*(ranks-1)/2+ranks*((rank*count+i)%17));
    if(op=="all_gather")return source_value(static_cast<int>(i/count),i%count);
    if(op=="broadcast")return source_value(0,i);
    if(op=="point_to_point")return source_value((rank+ranks-1)%ranks,i);
    throw std::runtime_error("unknown reference operation");
}

