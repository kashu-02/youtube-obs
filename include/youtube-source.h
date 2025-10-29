#ifndef YOUTUBE_SOURCE_H
#define YOUTUBE_SOURCE_H

#include <obs-module.h>
#include <util/threading.h>
#include <util/platform.h>

#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/imgutils.h>
#include <libswscale/swscale.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * YouTube Live Source structure
 */
struct youtube_source {
	obs_source_t *source;

	// Stream URL
	char *url;
	char *stream_url; // Actual stream URL resolved from YouTube URL

	// FFmpeg components
	AVFormatContext *format_ctx;
	AVCodecContext *video_codec_ctx;
	AVCodecContext *audio_codec_ctx;
	struct SwsContext *sws_ctx;

	int video_stream_index;
	int audio_stream_index;

	// Threading
	pthread_t thread;
	bool active;
	bool stopping;

	// Frame data
	uint32_t width;
	uint32_t height;
	enum AVPixelFormat pixel_format;

	// Synchronization
	pthread_mutex_t mutex;
};

/**
 * Initialize the YouTube source
 */
extern void youtube_source_init();

/**
 * Create a new YouTube source instance
 */
extern void *youtube_source_create(obs_data_t *settings, obs_source_t *source);

/**
 * Destroy a YouTube source instance
 */
extern void youtube_source_destroy(void *data);

/**
 * Update YouTube source settings
 */
extern void youtube_source_update(void *data, obs_data_t *settings);

/**
 * Get default settings for YouTube source
 */
extern void youtube_source_defaults(obs_data_t *settings);

/**
 * Get properties for YouTube source
 */
extern obs_properties_t *youtube_source_properties(void *data);

/**
 * Get width of YouTube source
 */
extern uint32_t youtube_source_get_width(void *data);

/**
 * Get height of YouTube source
 */
extern uint32_t youtube_source_get_height(void *data);

/**
 * Start/stop the YouTube source
 */
extern void youtube_source_activate(void *data);
extern void youtube_source_deactivate(void *data);

/**
 * Resolve YouTube URL to direct stream URL using yt-dlp
 */
extern char *resolve_youtube_url(const char *youtube_url);

#ifdef __cplusplus
}
#endif

#endif // YOUTUBE_SOURCE_H
