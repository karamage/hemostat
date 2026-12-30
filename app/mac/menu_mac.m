// macOS のメニューバーに、ui.Menu の中身を取り付ける。
// Blood v0.0.27 の ui はメニューの組み立てだけを持ち、OS へ渡す入口がないため、ここで補う。
// ui が最初から作る App、編集、表示、ウインドウの各メニューは残し、見出しの訳と項目の追加だけを行う。
#import <AppKit/AppKit.h>
#include <stdint.h>

extern uint64_t blood_ui_post_event(uint64_t host, uint64_t kind, uint64_t mods, int64_t a, int64_t b);

enum { EV_MENU = 9 };                                          // ui.engine.EV_MENU
enum { WIRE_VERSION = 1, TAG_ITEM = 1, TAG_LINE = 2, TAG_OPEN = 3, TAG_CLOSE = 4 };
enum { FLAG_ENABLED = 1, FLAG_CHECKED = 2, FLAG_KEY = 4 };
enum { MOD_SHIFT = 1, MOD_ALT = 2, MOD_CTRL = 4, MOD_SUPER = 8 }; // ui.tokens.MOD_*

@interface HemostatMenuTarget : NSObject
@end

static uint64_t g_host = 0;
static HemostatMenuTarget *g_target = nil;
// 前回足した項目。取り付け直すときに外す。
static NSMutableArray<NSMenuItem *> *g_added = nil;

@implementation HemostatMenuTarget
// b は、キーで選ばれたら 1。日本語の変換中に、入力方式のキーを奪わないために使う。
- (void)hemostatChoose:(NSMenuItem *)item {
    blood_ui_post_event(g_host, EV_MENU, 0, item.tag, NSApp.currentEvent.type == NSEventTypeKeyDown ? 1 : 0);
}
- (BOOL)validateMenuItem:(NSMenuItem *)item { return [item.representedObject boolValue]; }
@end

typedef struct { const uint8_t *p; size_t n, at; bool bad; } Reader;

static uint64_t take(Reader *r, size_t bytes) {
    if (r->bad || r->n - r->at < bytes) { r->bad = true; return 0; }
    uint64_t v = 0;
    for (size_t i = 0; i < bytes; i++) v |= (uint64_t)r->p[r->at + i] << (8 * i);
    r->at += bytes;
    return v;
}
static NSString *take_text(Reader *r) {
    size_t n = (size_t)take(r, 2);
    if (r->bad || r->n - r->at < n) { r->bad = true; return @""; }
    NSString *s = [[NSString alloc] initWithBytes:r->p + r->at length:n encoding:NSUTF8StringEncoding];
    r->at += n;
    if (!s) r->bad = true;
    return s ? s : @"";
}

static NSString *key_text(uint32_t code, bool shift) {
    unichar c;
    switch (code) {                                            // ui.tokens.KEY_*
        case 57350: c = NSLeftArrowFunctionKey; break;
        case 57351: c = NSRightArrowFunctionKey; break;
        case 57352: c = NSUpArrowFunctionKey; break;
        case 57353: c = NSDownArrowFunctionKey; break;
        default:
            if (code == 0 || code > 0x7F) return @"";
            c = (unichar)(shift && code >= 'a' && code <= 'z' ? code - 32 : code);
    }
    return [NSString stringWithCharacters:&c length:1];
}

static NSMenuItem *take_item(Reader *r) {
    uint8_t flags = (uint8_t)take(r, 1);
    uint32_t tag = (uint32_t)take(r, 4);
    NSString *title = take_text(r);
    NSMenuItem *item = [[NSMenuItem alloc] initWithTitle:title action:@selector(hemostatChoose:) keyEquivalent:@""];
    if (flags & FLAG_KEY) {
        uint32_t code = (uint32_t)take(r, 4);
        uint16_t mods = (uint16_t)take(r, 2);
        // 無効な項目に割り当てると AppKit がキーを飲み込み、理由の案内も出せなくなる。その間はアプリ本体に届かせる。
        item.keyEquivalent = (flags & FLAG_ENABLED) ? key_text(code, (mods & MOD_SHIFT) != 0) : @"";
        item.keyEquivalentModifierMask = ((mods & MOD_SHIFT) ? NSEventModifierFlagShift : 0) | ((mods & MOD_ALT) ? NSEventModifierFlagOption : 0)
            | ((mods & MOD_CTRL) ? NSEventModifierFlagControl : 0) | ((mods & MOD_SUPER) ? NSEventModifierFlagCommand : 0);
    }
    item.tag = (NSInteger)tag;
    item.target = g_target;
    item.representedObject = @((flags & FLAG_ENABLED) != 0);
    item.state = (flags & FLAG_CHECKED) ? NSControlStateValueOn : NSControlStateValueOff;
    return item;
}

// ui が用意したメニューを、その中の代表的な操作で見分ける。
static NSMenuItem *standard(NSMenu *bar, SEL action) {
    for (NSMenuItem *top in bar.itemArray) {
        for (NSMenuItem *it in top.submenu.itemArray) if (it.action == action) return top;
    }
    return nil;
}

typedef struct { const char *action; __unsafe_unretained NSString *ja, *en; } Name;

static void translate(NSMenu *bar, bool english) {
    const Name names[] = {
        {"hide:", @"Hemostat を隠す", @"Hide Hemostat"}, {"hideOtherApplications:", @"ほかを隠す", @"Hide Others"},
        {"unhideAllApplications:", @"すべてを表示", @"Show All"}, {"cmdQuit:", @"Hemostat を終了", @"Quit Hemostat"},
        {"undo:", @"取り消す", @"Undo"}, {"redo:", @"やり直す", @"Redo"}, {"cut:", @"カット", @"Cut"}, {"copy:", @"コピー", @"Copy"},
        {"paste:", @"ペースト", @"Paste"}, {"selectAll:", @"すべてを選択", @"Select All"},
        {"performMiniaturize:", @"しまう", @"Minimize"}, {"performZoom:", @"拡大／縮小", @"Zoom"}, {"performClose:", @"ウインドウを閉じる", @"Close Window"},
        {"toggleFullScreen:", @"フルスクリーン表示の切り替え", @"Toggle Full Screen"},
    };
    for (NSMenuItem *top in bar.itemArray) {
        for (NSMenuItem *it in top.submenu.itemArray) {
            for (size_t i = 0; i < sizeof names / sizeof *names; i++) {
                if (it.action == sel_registerName(names[i].action)) it.title = english ? names[i].en : names[i].ja;
            }
        }
    }
    const Name tops[] = {{"undo:", @"編集", @"Edit"}, {"toggleFullScreen:", @"表示", @"View"}, {"performMiniaturize:", @"ウインドウ", @"Window"}};
    for (size_t i = 0; i < sizeof tops / sizeof *tops; i++) {
        NSMenuItem *top = standard(bar, sel_registerName(tops[i].action));
        top.submenu.title = english ? tops[i].en : tops[i].ja;
        top.title = top.submenu.title;
    }
}

static void add(NSMenu *menu, NSMenuItem *item, NSInteger at) {
    [menu insertItem:item atIndex:at];
    [g_added addObject:item];
}

// wire は ui.Menu.encode の形式。最上位は見出しだけで、中に項目と区切り線が並ぶ。
// "@app" "@edit" "@view" は ui のメニューへの追加、"@window" はその位置の目印、"@help" はヘルプ。
// 1 = 取り付けた、0 = 取り付けられない。
uint64_t hemostat_menu_install(uint64_t host, const uint8_t *wire, size_t len, uint64_t english) {
    if (![NSThread isMainThread] || !NSApp.mainMenu || !wire) return 0;
    @autoreleasepool {
        NSMenu *bar = NSApp.mainMenu;
        Reader r = { .p = wire, .n = len };
        if (take(&r, 1) != WIRE_VERSION) return 0;
        g_host = host;
        if (!g_target) g_target = [[HemostatMenuTarget alloc] init];
        for (NSMenuItem *old in g_added) [old.menu removeItem:old];
        g_added = [NSMutableArray array];
        translate(bar, english != 0);

        NSInteger at = 0;                                      // 次の見出しを置く位置
        while (!r.bad && r.at < r.n) {
            if (take(&r, 1) != TAG_OPEN) return 0;
            NSString *name = take_text(&r);
            NSMenuItem *top = [name isEqualToString:@"@app"] ? standard(bar, sel_registerName("cmdQuit:"))
                : [name isEqualToString:@"@edit"] ? standard(bar, @selector(undo:))
                : [name isEqualToString:@"@view"] ? standard(bar, @selector(toggleFullScreen:))
                : [name isEqualToString:@"@window"] ? standard(bar, @selector(performMiniaturize:)) : nil;
            bool own = top == nil;
            if (own) {
                bool help = [name isEqualToString:@"@help"];
                NSString *title = help ? (english ? @"Help" : @"ヘルプ") : name;
                top = [[NSMenuItem alloc] initWithTitle:title action:NULL keyEquivalent:@""];
                top.submenu = [[NSMenu alloc] initWithTitle:title];
                add(bar, top, at);
                if (help) NSApp.helpMenu = top.submenu;        // 項目を検索する欄が付く
            }
            at = [bar indexOfItem:top] + 1;
            // 編集メニューでは末尾に、ほかでは先頭に足す。
            bool tail = !own && [name isEqualToString:@"@edit"];
            NSInteger row = own || !tail ? 0 : top.submenu.numberOfItems;
            NSInteger first = row;
            for (;;) {
                uint8_t tag = (uint8_t)take(&r, 1);
                if (r.bad || tag == TAG_CLOSE) break;
                if (tag == TAG_LINE) { add(top.submenu, [NSMenuItem separatorItem], row++); continue; }
                if (tag != TAG_ITEM) return 0;
                NSMenuItem *item = take_item(&r);
                if (!r.bad) add(top.submenu, item, row++);
            }
            if (!own && row > first) add(top.submenu, [NSMenuItem separatorItem], tail ? first : row);
        }
        return r.bad ? 0 : 1;
    }
}
