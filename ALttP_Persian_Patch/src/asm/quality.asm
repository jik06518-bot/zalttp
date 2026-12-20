if !redux == 0
; Keep the full title animation when idle; accept Start once the intro
; has reached the same title entry phase in either ROM variant.
org $8CC123
    db $04

; Both callers already check movement locks and take the native Start path
; first. Return the native X-button test so the map takes precedence.
org $8288F9
    jsl CycleYItemWithShoulders
org $82A55A
    jsl CycleYItemWithShoulders

; Guard effects and bird graphics that can flicker over the menus.
org $88832D
    jsl ReadMenuEffectGraphics
    nop #2
endif
; Compare only the module byte, independently of the active submenu.
org $80876B
    jsl ReadMenuBirdGraphics
    nop #2

if !redux == 0
org $8ED6C8
    jsl GetFormArmor
org $9BEDFB
    jsl GetFormArmor
org $9BEE1D
    jsl GetFormGloves
endif

org $C0B000
if !redux == 0
CycleYItemWithShoulders:
    lda $F6
    and.b #$70
    cmp.b #$10
    beq .search
    cmp.b #$20
    bne .native
.search:
    phx
    phy
    ldx.w $0202
    cpx.b #21
    bcc .valid
    ldx.b #0
.valid:
    ldy.b #20           ; Bound the search even if the player owns nothing.
.step:
    lda $F6
    bit.b #$10
    bne .right
    cpx.b #2
    bcc .left_wrap
    dex
    bra .owned
.left_wrap:
    ldx.b #20
    bra .owned
.right:
    inx
    cpx.b #21
    bcc .owned
    ldx.b #1
.owned:
    lda.l $7EF33F,x     ; The native inventory order and bottle selector.
    bne .equip
    dey
    bne .step
    bra .restore
.equip:
    cpx.w $0202
    beq .restore
    stx.w $0202
    lda.l $8DFA15,x     ; Native inventory ID to Y-button action.
    sta.w $0303
    jsl $8DFA58          ; Rebuild the HUD in the original drawing routine.
    lda.b #$20
    sta.w $012F
.restore:
    ply
    plx
.native:
    lda $F6
    and.b #$40
    rtl

ReadMenuEffectGraphics:
    stx.w $0FA0
    lda $10
    cmp.b #$0E
    bne .original
    lda $11
    cmp.b #1
    bne .skip
.original:
    lda.w $0C4A,x
    rtl
.skip:
    lda.b #0
    rtl
endif

ReadMenuBirdGraphics:
    sta.w $0AF2
    lda $10
    and.w #$00FF
    cmp.w #$000E
    bne .original
    stz.w $0AF4
.original:
    lda.w $0AF4
    rtl

if !redux == 0
GetFormArmor:
    lda $02E0
    ora $56
    and.w #$00FF
    beq .equipped
    lda.w #3           ; The bunny palette follows the active form.
    rtl
.equipped:
    lda.l $7EF35B
    rtl

GetFormGloves:
    lda $02E0
    ora $56
    and.w #$00FF
    beq .equipped
    lda.w #0
    rtl
.equipped:
    lda.l $7EF354
    rtl
endif
