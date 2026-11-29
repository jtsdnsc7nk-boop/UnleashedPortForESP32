idf_component_register(
    SRCS
        "version.c"
        "microtar.c"
        "pipe.c"
        "md5_calc.c"
        "hex.c"
        "args.c"
        "dir_walk.c"
        "compress.c"
        "value_index.c"
        "path.c"
        "name_generator.c"
        "strint.c"
        "property.c"
        "saved_struct.c"
        "float_tools.c"
        "manchester_decoder.c"
        "manchester_encoder.c"
        "settings_helpers/submenu_based.c"
        "tar/tar_archive.c"
        "cli/cli_ansi.c"
        "cli/cli_command.c"
        "cli/cli_registry.c"
        "cli/shell/cli_shell.c"
        "cli/shell/cli_shell_completions.c"
        "cli/shell/cli_shell_line.c"
        "stream/stream.c"
        "stream/file_stream.c"
        "stream/string_stream.c"
        "stream/buffered_file_stream.c"
        "stream/stream_cache.c"
        "bit_buffer.c"
        "simple_array.c"
        "keys_dict.c"
        "pretty_format.c"
        "../../lib/toolbox/protocols/protocol_dict.c"
        "../../lib/toolbox/pulse_protocols/pulse_glue.c"
        "../../lib/toolbox/buffer_stream.c"
        "../../lib/toolbox/varint.c"
        "../../lib/toolbox/str_buffer.c"
    INCLUDE_DIRS "." "stream" "../../lib/toolbox/protocols" "../../lib/toolbox/pulse_protocols" "../.."
    REQUIRES mlib furi storage flipper_application loader gui archive mbedtls
    PRIV_REQUIRES heatshrink
)

# Firmware identity from git (shown by qUnleashed / qFlipper as the commit).
# Re-run when the git index changes so a new commit gets picked up.
find_package(Git QUIET)
set(FW_GIT_HASH "unknown")
set(FW_GIT_DIRTY 0)
if(GIT_FOUND)
    execute_process(COMMAND ${GIT_EXECUTABLE} rev-parse --short=8 HEAD
        WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
        OUTPUT_VARIABLE _fw_hash OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
    if(_fw_hash)
        set(FW_GIT_HASH "${_fw_hash}")
    endif()
    execute_process(COMMAND ${GIT_EXECUTABLE} status --porcelain --untracked-files=no
        WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
        OUTPUT_VARIABLE _fw_status OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
    if(_fw_status)
        set(FW_GIT_DIRTY 1)
    endif()
    execute_process(COMMAND ${GIT_EXECUTABLE} rev-parse --git-dir
        WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
        OUTPUT_VARIABLE _fw_git_dir OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
    if(_fw_git_dir)
        get_filename_component(_fw_git_dir "${_fw_git_dir}" ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR})
        if(EXISTS "${_fw_git_dir}/index")
            set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${_fw_git_dir}/index")
        endif()
    endif()
endif()
# Flipper format (dd-mm-yyyy): qFlipper shows nothing for other formats.
string(TIMESTAMP FW_BUILD_DATE "%d-%m-%Y")
set_source_files_properties(version.c PROPERTIES COMPILE_DEFINITIONS
    "FW_GIT_HASH=\"${FW_GIT_HASH}\";FW_GIT_DIRTY=${FW_GIT_DIRTY};FW_BUILD_DATE=\"${FW_BUILD_DATE}\"")
