#pragma once

namespace banana::board_audio
{
// The lid clears the shell at the end of the initial 160 ms slide.
// Test crossings, not exact frame times. A reversal in flight is not a second lift.
inline const char* cue(float wasOpen, float open, float wasHop, float hop,
                       bool moved, bool closing, bool motion)
{
    constexpr float hinge = 160.f / 420.f;
    if (wasOpen < hinge && open >= hinge) return "boardLift";
    if (wasOpen >= hinge && open < hinge) return "boardSeat";
    if (closing || open < 1.f) return nullptr;
    if (!motion) return moved ? "boardSeat" : nullptr;
    if (wasHop == 1.f && hop < 1.f) return "boardLift";
    if (wasHop < 1.f && hop == 1.f) return "boardSeat";
    return nullptr;
}
}
