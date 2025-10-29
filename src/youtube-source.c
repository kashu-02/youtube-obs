#include "youtube-source.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Thread function for reading and decoding stream
static void *youtube_thread(void *data);

/**
 * Resolve YouTube URL to direct stream URL using yt-dlp
 */
char *resolve_youtube_url(const char *youtube_url)
{
	char command[2048];
	char *stream_url = NULL;
	FILE *fp;
	char buffer[2048];

	// Use yt-dlp to get the best stream URL
	snprintf(command, sizeof(command),
		 "yt-dlp -f 'best[ext=mp4]/best' -g '%s' 2>/dev/null",
		 youtube_url);

	fp = popen(command, "r");
	if (!fp) {
		blog(LOG_ERROR, "Failed to execute yt-dlp");
		return NULL;
	}

	// Read the first line (video URL)
	if (fgets(buffer, sizeof(buffer), fp)) {
		// Remove newline
		buffer[strcspn(buffer, "\n")] = 0;
		stream_url = bstrdup(buffer);
	}

	pclose(fp);

	if (!stream_url || strlen(stream_url) == 0) {
		blog(LOG_ERROR, "Failed to resolve YouTube URL: %s",
		     youtube_url);
		if (stream_url)
			bfree(stream_url);
		return NULL;
	}

	blog(LOG_INFO, "Resolved YouTube URL to: %s", stream_url);
	return stream_url;
}

/**
 * Initialize FFmpeg components
 */
static bool init_ffmpeg(struct youtube_source *yt)
{
	int ret;

	// Allocate format context
	yt->format_ctx = avformat_alloc_context();
	if (!yt->format_ctx) {
		blog(LOG_ERROR, "Failed to allocate format context");
		return false;
	}

	// Open stream
	ret = avformat_open_input(&yt->format_ctx, yt->stream_url, NULL,
				  NULL);
	if (ret < 0) {
		blog(LOG_ERROR, "Failed to open stream: %s",
		     av_err2str(ret));
		return false;
	}

	// Find stream info
	ret = avformat_find_stream_info(yt->format_ctx, NULL);
	if (ret < 0) {
		blog(LOG_ERROR, "Failed to find stream info: %s",
		     av_err2str(ret));
		return false;
	}

	// Find video stream
	yt->video_stream_index = -1;
	for (unsigned int i = 0; i < yt->format_ctx->nb_streams; i++) {
		if (yt->format_ctx->streams[i]->codecpar->codec_type ==
		    AVMEDIA_TYPE_VIDEO) {
			yt->video_stream_index = i;
			break;
		}
	}

	if (yt->video_stream_index == -1) {
		blog(LOG_ERROR, "No video stream found");
		return false;
	}

	// Get video codec
	AVCodecParameters *codecpar =
		yt->format_ctx->streams[yt->video_stream_index]->codecpar;
	const AVCodec *codec = avcodec_find_decoder(codecpar->codec_id);
	if (!codec) {
		blog(LOG_ERROR, "Failed to find codec");
		return false;
	}

	// Allocate codec context
	yt->video_codec_ctx = avcodec_alloc_context3(codec);
	if (!yt->video_codec_ctx) {
		blog(LOG_ERROR, "Failed to allocate codec context");
		return false;
	}

	// Copy codec parameters
	ret = avcodec_parameters_to_context(yt->video_codec_ctx, codecpar);
	if (ret < 0) {
		blog(LOG_ERROR, "Failed to copy codec parameters: %s",
		     av_err2str(ret));
		return false;
	}

	// Open codec
	ret = avcodec_open2(yt->video_codec_ctx, codec, NULL);
	if (ret < 0) {
		blog(LOG_ERROR, "Failed to open codec: %s", av_err2str(ret));
		return false;
	}

	// Store video dimensions
	yt->width = yt->video_codec_ctx->width;
	yt->height = yt->video_codec_ctx->height;
	yt->pixel_format = yt->video_codec_ctx->pix_fmt;

	blog(LOG_INFO, "Video stream opened: %dx%d", yt->width, yt->height);

	return true;
}

/**
 * Cleanup FFmpeg components
 */
static void cleanup_ffmpeg(struct youtube_source *yt)
{
	if (yt->sws_ctx) {
		sws_freeContext(yt->sws_ctx);
		yt->sws_ctx = NULL;
	}

	if (yt->video_codec_ctx) {
		avcodec_free_context(&yt->video_codec_ctx);
		yt->video_codec_ctx = NULL;
	}

	if (yt->format_ctx) {
		avformat_close_input(&yt->format_ctx);
		yt->format_ctx = NULL;
	}
}

/**
 * Thread function for reading and decoding stream
 */
static void *youtube_thread(void *data)
{
	struct youtube_source *yt = data;
	AVPacket *packet = av_packet_alloc();
	AVFrame *frame = av_frame_alloc();
	AVFrame *rgb_frame = av_frame_alloc();

	if (!packet || !frame || !rgb_frame) {
		blog(LOG_ERROR, "Failed to allocate packet/frame");
		goto cleanup;
	}

	// Allocate RGB frame buffer
	rgb_frame->format = AV_PIX_FMT_BGRA;
	rgb_frame->width = yt->width;
	rgb_frame->height = yt->height;
	av_frame_get_buffer(rgb_frame, 32);

	// Initialize scaler context
	yt->sws_ctx = sws_getContext(
		yt->width, yt->height, yt->pixel_format, yt->width, yt->height,
		AV_PIX_FMT_BGRA, SWS_BILINEAR, NULL, NULL, NULL);

	if (!yt->sws_ctx) {
		blog(LOG_ERROR, "Failed to create scaler context");
		goto cleanup;
	}

	blog(LOG_INFO, "YouTube stream thread started");

	// Main decode loop
	while (yt->active && !yt->stopping) {
		int ret = av_read_frame(yt->format_ctx, packet);
		if (ret < 0) {
			if (ret == AVERROR_EOF) {
				blog(LOG_INFO, "Stream ended");
			} else {
				blog(LOG_ERROR, "Error reading frame: %s",
				     av_err2str(ret));
			}
			break;
		}

		// Process video packets
		if (packet->stream_index == yt->video_stream_index) {
			ret = avcodec_send_packet(yt->video_codec_ctx, packet);
			if (ret < 0) {
				blog(LOG_ERROR, "Error sending packet: %s",
				     av_err2str(ret));
				av_packet_unref(packet);
				continue;
			}

			while (ret >= 0) {
				ret = avcodec_receive_frame(yt->video_codec_ctx,
							    frame);
				if (ret == AVERROR(EAGAIN) ||
				    ret == AVERROR_EOF) {
					break;
				} else if (ret < 0) {
					blog(LOG_ERROR,
					     "Error receiving frame: %s",
					     av_err2str(ret));
					break;
				}

				// Convert frame to BGRA
				sws_scale(yt->sws_ctx,
					  (const uint8_t *const *)frame->data,
					  frame->linesize, 0, yt->height,
					  rgb_frame->data, rgb_frame->linesize);

				// Send frame to OBS
				struct obs_source_frame obs_frame = {0};
				obs_frame.data[0] = rgb_frame->data[0];
				obs_frame.linesize[0] = rgb_frame->linesize[0];
				obs_frame.width = yt->width;
				obs_frame.height = yt->height;
				obs_frame.format = VIDEO_FORMAT_BGRA;
				obs_frame.timestamp =
					os_gettime_ns(); // Use current time for now

				pthread_mutex_lock(&yt->mutex);
				if (yt->active) {
					obs_source_output_video(yt->source,
								&obs_frame);
				}
				pthread_mutex_unlock(&yt->mutex);
			}
		}

		av_packet_unref(packet);
	}

cleanup:
	if (rgb_frame) {
		av_frame_free(&rgb_frame);
	}
	if (frame) {
		av_frame_free(&frame);
	}
	if (packet) {
		av_packet_free(&packet);
	}

	blog(LOG_INFO, "YouTube stream thread stopped");
	return NULL;
}

/**
 * Create a new YouTube source instance
 */
void *youtube_source_create(obs_data_t *settings, obs_source_t *source)
{
	struct youtube_source *yt = bzalloc(sizeof(struct youtube_source));
	yt->source = source;
	yt->video_stream_index = -1;
	pthread_mutex_init(&yt->mutex, NULL);

	youtube_source_update(yt, settings);

	return yt;
}

/**
 * Destroy a YouTube source instance
 */
void youtube_source_destroy(void *data)
{
	struct youtube_source *yt = data;

	if (yt->active) {
		youtube_source_deactivate(yt);
	}

	pthread_mutex_destroy(&yt->mutex);

	if (yt->url) {
		bfree(yt->url);
	}
	if (yt->stream_url) {
		bfree(yt->stream_url);
	}

	bfree(yt);
}

/**
 * Update YouTube source settings
 */
void youtube_source_update(void *data, obs_data_t *settings)
{
	struct youtube_source *yt = data;
	const char *url = obs_data_get_string(settings, "url");

	pthread_mutex_lock(&yt->mutex);

	// Update URL if changed
	if (!yt->url || strcmp(yt->url, url) != 0) {
		if (yt->url) {
			bfree(yt->url);
		}
		yt->url = bstrdup(url);

		// If active, restart the stream
		if (yt->active) {
			pthread_mutex_unlock(&yt->mutex);
			youtube_source_deactivate(yt);
			youtube_source_activate(yt);
			pthread_mutex_lock(&yt->mutex);
		}
	}

	pthread_mutex_unlock(&yt->mutex);
}

/**
 * Get default settings for YouTube source
 */
void youtube_source_defaults(obs_data_t *settings)
{
	obs_data_set_default_string(settings, "url", "");
}

/**
 * Get properties for YouTube source
 */
obs_properties_t *youtube_source_properties(void *data)
{
	UNUSED_PARAMETER(data);

	obs_properties_t *props = obs_properties_create();

	obs_properties_add_text(props, "url", "YouTube Live URL",
				OBS_TEXT_DEFAULT);

	return props;
}

/**
 * Get width of YouTube source
 */
uint32_t youtube_source_get_width(void *data)
{
	struct youtube_source *yt = data;
	return yt->width;
}

/**
 * Get height of YouTube source
 */
uint32_t youtube_source_get_height(void *data)
{
	struct youtube_source *yt = data;
	return yt->height;
}

/**
 * Activate the YouTube source (start streaming)
 */
void youtube_source_activate(void *data)
{
	struct youtube_source *yt = data;

	if (yt->active) {
		return;
	}

	if (!yt->url || strlen(yt->url) == 0) {
		blog(LOG_WARNING, "No URL set for YouTube source");
		return;
	}

	blog(LOG_INFO, "Activating YouTube source: %s", yt->url);

	// Resolve YouTube URL
	yt->stream_url = resolve_youtube_url(yt->url);
	if (!yt->stream_url) {
		blog(LOG_ERROR, "Failed to resolve YouTube URL");
		return;
	}

	// Initialize FFmpeg
	if (!init_ffmpeg(yt)) {
		blog(LOG_ERROR, "Failed to initialize FFmpeg");
		if (yt->stream_url) {
			bfree(yt->stream_url);
			yt->stream_url = NULL;
		}
		return;
	}

	// Start thread
	yt->active = true;
	yt->stopping = false;
	pthread_create(&yt->thread, NULL, youtube_thread, yt);
}

/**
 * Deactivate the YouTube source (stop streaming)
 */
void youtube_source_deactivate(void *data)
{
	struct youtube_source *yt = data;

	if (!yt->active) {
		return;
	}

	blog(LOG_INFO, "Deactivating YouTube source");

	// Signal thread to stop
	pthread_mutex_lock(&yt->mutex);
	yt->stopping = true;
	pthread_mutex_unlock(&yt->mutex);

	// Wait for thread to finish
	pthread_join(yt->thread, NULL);

	yt->active = false;

	// Cleanup FFmpeg
	cleanup_ffmpeg(yt);

	if (yt->stream_url) {
		bfree(yt->stream_url);
		yt->stream_url = NULL;
	}
}
