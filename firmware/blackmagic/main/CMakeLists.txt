# Build pinned BMD sources with generated, reviewable performance overlays.
get_filename_component(WD_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../.." ABSOLUTE)
set(BMD_ROOT "${WD_ROOT}/vendor/esp32_blackmagic/main")
set(WD_GEN "${CMAKE_CURRENT_BINARY_DIR}/wd-generated")
if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    execute_process(COMMAND "${PYTHON}" "${WD_ROOT}/scripts/prepare-blackmagic.py"
        --output "${WD_GEN}" RESULT_VARIABLE overlay_result)
    if(NOT overlay_result EQUAL 0)
        message(FATAL_ERROR "Black Magic overlay generation failed")
    endif()
endif()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${WD_ROOT}/scripts/prepare-blackmagic.py")
file(GLOB bmd_core_sources "${BMD_ROOT}/*.c")
file(GLOB bmd_target_sources "${BMD_ROOT}/target/*.c")
file(GLOB stm32flash_sources "${BMD_ROOT}/stm32flash/*.c")
file(GLOB wd_backend_sources "${WD_ROOT}/firmware/blackmagic/backend/*.c")
foreach(name platform.c swdptap.c rtt.c main.c wifi.c gdb_if.c gdb_main.c gdb_packet.c)
    list(REMOVE_ITEM bmd_core_sources "${BMD_ROOT}/${name}")
    list(APPEND bmd_core_sources "${WD_GEN}/${name}")
endforeach()
list(REMOVE_ITEM bmd_target_sources "${BMD_ROOT}/target/adiv5.c")
list(APPEND bmd_target_sources "${WD_GEN}/target/adiv5.c")
list(REMOVE_ITEM bmd_target_sources "${BMD_ROOT}/target/adiv5_swd.c")
list(APPEND bmd_target_sources "${WD_GEN}/target/adiv5_swd.c")
list(REMOVE_ITEM bmd_target_sources "${BMD_ROOT}/target/cortexm.c")
list(APPEND bmd_target_sources "${WD_GEN}/target/cortexm.c")
list(FILTER bmd_target_sources EXCLUDE REGEX "/(jtagtap_generic|swdptap_generic)\\.c$")
idf_component_register(SRCS ${bmd_core_sources} ${bmd_target_sources}
    ${stm32flash_sources} ${wd_backend_sources}
    "${WD_ROOT}/vendor/segger-rtt/RTT/SEGGER_RTT.c"
    "${WD_ROOT}/integration/scv2_rtt_sink.c"
    INCLUDE_DIRS "${BMD_ROOT}" "${BMD_ROOT}/target" "${BMD_ROOT}/stm32flash"
    "../backend" "../perf" "${WD_ROOT}/vendor/segger-rtt/RTT"
    REQUIRES driver esp_wifi esp_event esp_netif esp_timer nvs_flash lwip)
target_compile_definitions(${COMPONENT_LIB} PRIVATE ENABLE_RTT=1 CONFIG_BMDA=0
    NO_LIBOPENCM3=1 BMD_ESP32_GIT_VERSION="dfa618d-wd-rtt-recover1"
    RTT_UP_BUF_SIZE=4104U RTT_DOWN_BUF_SIZE=256U
    CONFIG_CORTEXM=1 CONFIG_CORTEXAR=1 CONFIG_RISCV=1 CONFIG_RISCV_ACCEL=1
    CONFIG_APOLLO3=1 CONFIG_AT32=1 CONFIG_CH32=1 CONFIG_CH579=1 CONFIG_EFM32=1
    CONFIG_GD32=1 CONFIG_HC32=1 CONFIG_HPM=1 CONFIG_LATTICE=1 CONFIG_LPC=1
    CONFIG_MM32=1 CONFIG_NRF=1 CONFIG_NXP=1 CONFIG_PUYA=1 CONFIG_RA=1
    CONFIG_RZ=1 CONFIG_RP=1 CONFIG_SAM=1 CONFIG_STM=1 CONFIG_TI=1
    CONFIG_TI_ICEPICK=1 CONFIG_XILINX=1)
target_compile_options(${COMPONENT_LIB} PRIVATE -O2 -Wno-error
    -Wno-char-subscripts -Wno-unused-parameter)
