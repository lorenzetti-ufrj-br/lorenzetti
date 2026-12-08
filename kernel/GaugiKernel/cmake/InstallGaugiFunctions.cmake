

function(gaugi_initialize)
  file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/python)
  file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/lib)
  file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/scripts)
  file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/data)
endfunction(gaugi_initialize)


function(gaugi_install_python_modules filepath module)
  get_filename_component(module_dir ${module} DIRECTORY)
  if(module_dir)
    file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/python/${module_dir})
  endif()
  message(STATUS "${filepath} -> ${CMAKE_BINARY_DIR}/python/${module}")
  execute_process(COMMAND ${CMAKE_COMMAND} -E create_symlink ${filepath} ${CMAKE_BINARY_DIR}/python/${module})
endfunction(gaugi_install_python_modules)


function(gaugi_install_scripts_modules filepath module)
  get_filename_component(module_dir ${module} DIRECTORY)
  if(module_dir)
    file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/scripts/${module_dir})
  endif()
  message(STATUS "${filepath} -> ${CMAKE_BINARY_DIR}/scripts/${module}")
  execute_process(COMMAND ${CMAKE_COMMAND} -E create_symlink ${filepath} ${CMAKE_BINARY_DIR}/scripts/${module})
endfunction(gaugi_install_scripts_modules)


function(gaugi_install_data_modules filepath module)
  get_filename_component(module_dir ${module} DIRECTORY)
  if(module_dir)
    file(MAKE_DIRECTORY ${CMAKE_BINARY_DIR}/data/${module_dir})
  endif()
  message(STATUS "${filepath} -> ${CMAKE_BINARY_DIR}/data/${module}")
  execute_process(COMMAND ${CMAKE_COMMAND} -E create_symlink ${filepath} ${CMAKE_BINARY_DIR}/data/${module})
endfunction(gaugi_install_data_modules)


set(LORENZETTI_FILES_REPO "lorenzetti-ufrj-br/lorenzetti-files" CACHE STRING "GitHub owner/repo for lorenzetti-files")
set(LORENZETTI_FILES_REF "main" CACHE STRING "Git branch, tag, or commit in lorenzetti-files")
set(LORENZETTI_FILES_BASE_URL "https://raw.githubusercontent.com/${LORENZETTI_FILES_REPO}/${LORENZETTI_FILES_REF}" CACHE STRING "Base raw URL for lorenzetti-files")
set(LORENZETTI_FILES_LOCAL_DIR "$ENV{LORENZETTI_FILES_DIR}" CACHE PATH "Optional local clone of lorenzetti-files for offline/dev builds")
option(LORENZETTI_FILES_FORCE_DOWNLOAD "Re-download files even if they already exist in build/data" OFF)


function(gaugi_download filename github_path)
  # Optional 3rd argument: target package directory under build/data/<pkg>/.
  # Defaults to the directory name of the calling CMakeLists.txt (e.g., GALTIC, ATLAS, GeoKernel, GenKernel).
  if(ARGC GREATER 2)
    set(_pkg "${ARGV2}")
  else()
    get_filename_component(_pkg "${CMAKE_CURRENT_SOURCE_DIR}" NAME)
  endif()

  set(_dest "${CMAKE_BINARY_DIR}/data/${_pkg}/${filename}")
  get_filename_component(_dest_dir "${_dest}" DIRECTORY)
  file(MAKE_DIRECTORY "${_dest_dir}")

  if(EXISTS "${_dest}" AND NOT LORENZETTI_FILES_FORCE_DOWNLOAD)
    message(STATUS "[gaugi_download] Cached: data/${_pkg}/${filename}")
    return()
  endif()

  # Check explicit local mirror (LORENZETTI_FILES_LOCAL_DIR / ENV{LORENZETTI_FILES_DIR})
  # or sibling ../lorenzetti-files checkout before falling back to GitHub download.
  set(_local_src "")
  if(LORENZETTI_FILES_LOCAL_DIR AND EXISTS "${LORENZETTI_FILES_LOCAL_DIR}/${github_path}")
    set(_local_src "${LORENZETTI_FILES_LOCAL_DIR}/${github_path}")
  elseif(EXISTS "${CMAKE_SOURCE_DIR}/../lorenzetti-files/${github_path}")
    set(_local_src "${CMAKE_SOURCE_DIR}/../lorenzetti-files/${github_path}")
  endif()

  if(_local_src)
    message(STATUS "[gaugi_download] Copying local: ${_local_src} -> data/${_pkg}/${filename}")
    configure_file("${_local_src}" "${_dest}" COPYONLY)
    return()
  endif()

  if(github_path MATCHES "^https?://")
    set(_url "${github_path}")
  else()
    set(_url "${LORENZETTI_FILES_BASE_URL}/${github_path}")
  endif()

  message(STATUS "[gaugi_download] Downloading ${_url} -> data/${_pkg}/${filename}")
  file(DOWNLOAD
    "${_url}"
    "${_dest}"
    STATUS _dl_status
    TLS_VERIFY ON
    SHOW_PROGRESS
  )
  list(GET _dl_status 0 _status_code)
  list(GET _dl_status 1 _status_msg)
  if(NOT _status_code EQUAL 0)
    file(REMOVE "${_dest}")
    message(FATAL_ERROR "[gaugi_download] Failed to download '${_url}' to '${_dest}': (${_status_code}) ${_status_msg}")
  endif()
endfunction(gaugi_download)


function( gaugi_finalize )
  file(GLOB SO_FILES ${CMAKE_BINARY_DIR}/*.so)
  FOREACH( SFILE ${SO_FILES})
    execute_process(POST_BUILD COMMAND ${CMAKE_COMMAND} -E create_symlink ${SFILE} ${CMAKE_BINARY_DIR}/lib/)
  ENDFOREACH()
endfunction( gaugi_finalize )
