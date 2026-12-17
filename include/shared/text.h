#pragma once
#include <string>
#include <string_view>

// Shared foundation library for KeepMD.
namespace keep {
std::wstring wide(std::string_view text);
std::string utf8(std::wstring_view text);
} // namespace keep
