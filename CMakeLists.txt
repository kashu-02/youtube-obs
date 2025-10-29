cmake_minimum_required(VERSION 3.16...3.26)

project(youtube-live-obs VERSION 1.0.0)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_C_STANDARD 11)

# Find libobs
find_package(libobs REQUIRED)

# Find FFmpeg
find_package(FFmpeg REQUIRED COMPONENTS avcodec avformat avutil swscale)

# Plugin sources
set(youtube-live-obs_SOURCES
    src/plugin-main.c
    src/youtube-source.c
)

set(youtube-live-obs_HEADERS
    include/youtube-source.h
)

# Create the plugin module
add_library(youtube-live-obs MODULE)

target_sources(youtube-live-obs PRIVATE
    ${youtube-live-obs_SOURCES}
    ${youtube-live-obs_HEADERS}
)

target_include_directories(youtube-live-obs PRIVATE
    ${CMAKE_SOURCE_DIR}/include
)

target_link_libraries(youtube-live-obs PRIVATE
    OBS::libobs
    FFmpeg::avcodec
    FFmpeg::avformat
    FFmpeg::avutil
    FFmpeg::swscale
)

# Set plugin properties
set_target_properties(youtube-live-obs PROPERTIES
    FOLDER "plugins"
    VERSION ${PROJECT_VERSION}
)

# Installation
if(OS_WINDOWS)
    set(OBS_PLUGIN_DESTINATION "obs-plugins/64bit")
elseif(OS_MACOS)
    set(OBS_PLUGIN_DESTINATION "${CMAKE_INSTALL_PREFIX}")
else()
    set(OBS_PLUGIN_DESTINATION "${CMAKE_INSTALL_LIBDIR}/obs-plugins")
endif()

install(TARGETS youtube-live-obs
    LIBRARY DESTINATION ${OBS_PLUGIN_DESTINATION}
)

# Install data files
install(DIRECTORY data/
    DESTINATION "${CMAKE_INSTALL_DATADIR}/obs/obs-plugins/youtube-live-obs"
    USE_SOURCE_PERMISSIONS
)
