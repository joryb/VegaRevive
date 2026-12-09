# Keep the diagnostic backend on ggml's generic attention operations.
set(VEGAREVIVE_GFX902_MMVQ_HEADER "${CMAKE_CURRENT_LIST_DIR}/gfx902-mmvq.h")
function(vegarevive_gfx902_attention)
    if(NOT TARGET ggml-hip OR NOT CMAKE_HIP_ARCHITECTURES STREQUAL "gfx902")
        message(FATAL_ERROR "The GFX902 build requires the native ggml HIP target")
    endif()
    get_target_property(sources ggml-hip SOURCES)
    set(dispatch "")
    foreach(source IN LISTS sources)
        if(source MATCHES "/ggml-cuda/fattn\\.cu$")
            set(dispatch "${source}")
        elseif(source MATCHES "/ggml-cuda/mmvq\\.cu$")
            # The host already selects the GCN launch geometry for Raven.
            set_property(SOURCE "${source}" TARGET_DIRECTORY ggml-hip APPEND PROPERTY
                         COMPILE_OPTIONS "-include${VEGAREVIVE_GFX902_MMVQ_HEADER}")
        elseif(source MATCHES "/template-instances/mmq-")
            # Use a bounded diagnostic build on the shared host. Template
            # bodies and supported quantizations remain unchanged.
            set_property(SOURCE "${source}" TARGET_DIRECTORY ggml-hip APPEND PROPERTY COMPILE_OPTIONS -O1)
        endif()
    endforeach()
    if(NOT dispatch)
        message(FATAL_ERROR "Pinned ggml FlashAttention dispatch source absent")
    endif()
    list(FILTER sources EXCLUDE REGEX "/fattn-[^/]+\\.cu$")
    set_property(TARGET ggml-hip PROPERTY SOURCES "${sources}")
    set_property(SOURCE "${dispatch}" TARGET_DIRECTORY ggml-hip APPEND PROPERTY COMPILE_DEFINITIONS GGML_CUDA_NO_FA)
    target_link_options(ggml-hip PRIVATE "LINKER:--no-undefined")
endfunction()

cmake_language(DEFER CALL vegarevive_gfx902_attention)
