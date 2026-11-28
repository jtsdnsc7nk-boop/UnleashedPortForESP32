/**
 * @file menu_style_unleashed.h
 * Adapter for main-menu styles taken from Unleashed firmware (GPLv3).
 *
 * Unleashed ships menu styles as loader plugins built against its MenuStyle
 * vtable (applications/system/menu_styles). This port draws its menu styles
 * inside components/gui/modules/menu.c instead, so the Unleashed layouts are
 * compiled into the firmware and called through this small adapter: menu.c
 * builds a UlMenuModel view of its own model and hands it to draw()/navigate().
 *
 * The struct layouts and helpers below mirror Unleashed's gui/modules/menu.h and
 * applications/system/menu_styles/menu_style_helpers.h.
 */
#pragma once

#include <furi.h>
#include "canvas.h"
#include "elements.h"
#include "icon_animation.h"
#include <input/input.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*UlMenuItemCallback)(void* context, uint32_t index);

/** Same layout as the MenuItem in menu.c (and in Unleashed) */
typedef struct {
    const char* label;
    IconAnimation* icon;
    uint32_t index;
    UlMenuItemCallback callback;
    void* callback_context;
} UlMenuItem;

typedef struct UlMenuStyle UlMenuStyle;

typedef struct {
    UlMenuItem* items;
    size_t count;
    size_t position;
    size_t scroll_counter;
    size_t offset;
    const UlMenuStyle* style;
} UlMenuModel;

struct UlMenuStyle {
    void (*draw)(Canvas* canvas, UlMenuModel* model);
    size_t (*navigate)(UlMenuModel* model, InputKey key);
};

extern const UlMenuStyle menu_style_ul_grid;
extern const UlMenuStyle menu_style_ul_macintosh;
extern const UlMenuStyle menu_style_ul_3d;

#ifdef MENU_STYLE_UL_IMPL
/* Names used verbatim by the Unleashed style sources */
#define MenuItem  UlMenuItem
#define MenuModel UlMenuModel
#define MenuStyle UlMenuStyle

static inline const char* menu_style_label(const MenuItem* item, bool shorter) {
    if(shorter) {
        if(strcmp(item->label, "125 kHz RFID") == 0) return "RFID";
        if(strcmp(item->label, "Sub-GHz") == 0) return "SubGHz";
    }
    return item->label;
}

static inline size_t menu_style_scroll(const MenuModel* model, bool selected) {
    return (selected && model->scroll_counter) ? model->scroll_counter - 1 : 0;
}

static inline void menu_style_icon_centered(
    Canvas* canvas,
    IconAnimation* icon,
    int32_t x,
    int32_t y,
    int32_t width,
    int32_t height) {
    canvas_draw_icon_animation(
        canvas,
        x + (width - icon_animation_get_width(icon)) / 2,
        y + (height - icon_animation_get_height(icon)) / 2,
        icon);
}

static inline size_t menu_style_navigate_wrap(const MenuModel* model, InputKey key) {
    if(key == InputKeyLeft) return model->position ? model->position - 1 : model->count - 1;
    if(key == InputKeyRight) return (model->position + 1) % model->count;
    return model->position;
}
#endif

#ifdef __cplusplus
}
#endif
