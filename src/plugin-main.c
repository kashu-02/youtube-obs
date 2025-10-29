#include <obs-module.h>
#include "youtube-source.h"

OBS_DECLARE_MODULE()
OBS_MODULE_USE_DEFAULT_LOCALE("youtube-live-obs", "en-US")

bool obs_module_load(void)
{
	blog(LOG_INFO, "YouTube Live OBS Plugin loaded (version 1.0.0)");

	struct obs_source_info youtube_source_info = {
		.id = "youtube_live_source",
		.type = OBS_SOURCE_TYPE_INPUT,
		.output_flags = OBS_SOURCE_ASYNC_VIDEO | OBS_SOURCE_AUDIO |
				OBS_SOURCE_DO_NOT_DUPLICATE,
		.get_name = [](void *) -> const char * {
			return obs_module_text("YouTubeLiveSource");
		},
		.create = youtube_source_create,
		.destroy = youtube_source_destroy,
		.update = youtube_source_update,
		.get_defaults = youtube_source_defaults,
		.get_properties = youtube_source_properties,
		.get_width = youtube_source_get_width,
		.get_height = youtube_source_get_height,
		.activate = youtube_source_activate,
		.deactivate = youtube_source_deactivate,
		.icon_type = OBS_ICON_TYPE_MEDIA,
	};

	obs_register_source(&youtube_source_info);

	return true;
}

void obs_module_unload(void)
{
	blog(LOG_INFO, "YouTube Live OBS Plugin unloaded");
}

const char *obs_module_name(void)
{
	return "YouTube Live Source";
}

const char *obs_module_description(void)
{
	return "Plugin to add YouTube live streams as OBS sources";
}
