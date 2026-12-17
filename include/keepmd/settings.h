#pragma once
#include "keepmd.h"
#include <filesystem>
#include <vector>
namespace keepmd {
struct RecentFile {
    std::filesystem::path path;
    size_t block = 0;
};
struct ReaderSettings {
    bool dark = false;
    bool toolbar = true;
    bool visual = true; // Edit in the visual (WYSIWYG) editor rather than Markdown source.
    float zoom = 1;
    float reading_width = 920;
    std::vector<RecentFile> recent;
    bool has_window_pos = false;
    bool maximized = false;
    int window_x = 0;
    int window_y = 0;
    int window_w = 1060;
    int window_h = 820;
    void remember(const std::filesystem::path &path, size_t block);
    size_t position(const std::filesystem::path &path) const;
};
ReaderSettings load_settings(const std::filesystem::path &path);
bool store_settings(const std::filesystem::path &path, const ReaderSettings &settings);
} // namespace keepmd
