; Global cosmetic preferences follow the existing skin + cheat flags, outside
; the three saves and their backups. The draft exists only during Dashboard.
!pref = $701FE3         ; indices 1..9, two marker bytes at +10
!draft = $7F1A50        ; indices 0..9
!category = $7F1A5A
!saved = $7F1A5B

org $E0A000
Limits:
    incbin "categories.bin"
; Optional offline profiles only change these ten initial values.
org $E0A020
Defaults:
    db 0,0,0,0,0,0,0,0,0,0
ValidateStyle:
    rep #$20
    lda.l !pref+10
    cmp.w #$4752
    sep #$20
    bne .new
    ldx #9
.test:
    lda.l !pref,x
    cmp.l Limits,x
    bcs .new
    dex
    bne .test
    rts
.new:
    ldx #9
.init:
    lda.l Defaults,x
    sta.l !pref,x
    dex
    bne .init
    lda.l !skinPref+1
    cmp #$A5
    beq .mark
    lda.l Defaults
    beq .mark
    sta.l !skinPref
    lda #$A5
    sta.l !skinPref+1
.mark:
    rep #$20
    lda.w #$4752
    sta.l !pref+10
    sep #$20
    rts

LoadDraft:
    ldx.w #9
.copy:
    lda.l !pref,x
    sta.l !draft,x
    dex
    bne .copy
    lda.l !old
    sta.l !draft
    sta.l !look
    lda #0
    sta.l !saved
    sta.l !category
    rts

StyleButtons:
    lda.l !step
    bpl .check
    ldx.w #9
.commit:
    lda.l !draft,x
    sta.l !pref,x
    dex
    bne .commit
    lda #1
    sta.l !saved
    rts
.check:
    lda.l !step+1
    bit #$40
    beq .up
    ldx.w #9
    lda #0
.reset:
    sta.l !draft,x
    dex
    bpl .reset
    sta.l !category
    bra .show
.up:
    bit #8
    beq .down
    lda.l !category
    bne .above
    lda #10
.above:
    dec
    bra .jump
.down:
    bit #4
    beq .value
    lda.l !category
    inc
    cmp #10
    bcc .jump
    lda #0
.jump:
    sta.l !category
    bra .show
.value:
    and #3
    beq .done
    rep #$20
    lda.l !category
    and.w #255
    tax
    sep #$20
    lda.l !step+1
    bit #1
    beq .back
    lda.l !draft,x
    inc
    cmp.l Limits,x
    bcc .put
    lda #0
    bra .put
.back:
    lda.l !draft,x
    bne .prev
    lda.l Limits,x
.prev:
    dec
.put:
    sta.l !draft,x
.show:
    lda.l !draft
    sta.l !look
    jsr DashPreview
.done:
    rts

StylePage:
    rep #$20
    lda.l !category
    and.w #255
    tax
    sep #$20
    lda.l !draft,x
    clc
    adc.l Limits+10,x
    rts

; Reload both native buffers while the PPU is still blank. Scene palettes
; wait for the game's own area transition, preserving fades and room lighting.
StyleRefresh:
    jsl $9BEDF9
    jsl $9BED03
    jsl $9BED29
    jsl $80D2C8
    jsl $80D308
    rep #$30
    lda.w $0AB2
    and.w #1
    xba
    lsr #2
    clc
    adc.w #$D660
    sta $00
    jsl StyleBank
    phb
    pea.w $7E7E
    plb
    plb
    ldy.w #62
.hud:
    lda [$00],y
    sta.w $C300,y
    sta.w $C500,y
    dey
    dey
    bne .hud
    plb
    sep #$30
    rts

org $E0B000
DashColors:
    incbin "dashboard_pal.bin"
assert pc() <= $E0D000
org $E0D000
MenuThemes:
    incbin "themes.bin"

; Select the native 3bpp source before expansion. No changes to possession,
; attack states, OAM attributes, sword damage or the shield test.
org $80D2D7
    jsl SwordArt
org $80D317
    jsl ShieldArt
org $9BEF36
    jsl StyleBank
    nop
org $9BEF51
    jsl StyleBank
    nop
org $9BEF7D
    jsl StyleBank
    nop
org $8ED741
    jsl GearRead
    rts
org $E0D400
SwordArt:
    lda.l !pref+1
    and.w #255
    beq .stock
    cmp.w #5
    bcc .end
    lda.w #2
.end:
    clc
    rtl
.stock:
    lda.l $7EF359
    and.w #255
    cmp.w #5
    bcc .end
    lda.w #0
    clc
    rtl
ShieldArt:
    lda.l !pref+2
    and.w #255
    beq .stock
    cmp.w #4
    bcc .end
    lda.w #3
.end:
    clc
    rtl
.stock:
    lda.l $7EF35A
    clc
    rtl
GearRead:
    sta $00
    jsl StyleBank
    ; Replace the complete short copy loop. The stock backward branch
    ; would otherwise land inside the long call at D741.
.loop:
    lda [$00]
    sta.l $7EC300,x
    sta.l $7EC500,x
    inc $00
    inc $00
    inx
    inx
    dey
    bpl .loop
    rtl

; A16. Mirrors occupy D8..DC, each at the same low word as the 1B
; palette. Leave everything outside the known table intervals in bank 1B.
StyleBank:
    lda $00
    cmp.w #$D218
    bcc .stock
    cmp.w #$D308
    bcc .people
    cmp.w #$D39E
    bcc .stock
    cmp.w #$D630
    bcc .fx
    cmp.w #$D648
    bcc .sword
    cmp.w #$D660
    bcc .shield
    cmp.w #$D6E0
    bcc .hud
    cmp.w #$D734
    bcc .stock
    cmp.w #$E544
    bcc .scene
    cmp.w #$E604
    bcc .stock
    cmp.w #$EBB4
    bcs .stock
.scene:
    lda.l !pref+6
    bra .bank
.people:
    lda.l !pref+7
    bra .bank
.fx:
    lda.l !pref+9
    bra .bank
.sword:
    lda.l !pref+1
    bra .bank
.shield:
    lda.l !pref+2
.bank:
    and.w #7
    beq .stock
    cmp.w #6
    bcc .mirror
    ; Last two sword/shield rows share D8:9000. DD..DF hold characters.
    sec
    sbc.w #6
    asl #6
    clc
    adc $00
    sec
    sbc.w #$4630
    sta $00
    lda.w #$D8
    sta $02
    rtl
.mirror:
    clc
    adc.w #$D7
    sta $02
    rtl
.stock:
    lda.w #$1B
    sta $02
    rtl
.hud:
    lda.l !pref+4
    and.w #7
    sta $02
    asl #2
    clc
    adc $02
    sta $02
    lda.l !pref+5
    and.w #7
    clc
    adc $02
    asl #7
    clc
    adc $00
    sec
    sbc.w #$5660
    sta $00
    lda.w #$D8
    sta $02
    rtl

; Convert the checked character+armor offset into that character's chosen
; costume record. Original rabbit palette lives at the same +90 offset.
Costume:
    pha
    and.w #127
    cmp.w #120
    bcs .done
    lda.l !pref+3
    and.w #7
    beq .done
    dec
    asl #2
    tax
    lda.l OutfitOffsets,x
    clc
    adc $01,s
    sta $01,s
.done:
    pla
    tax
    rtl
OutfitOffsets:
    dd $2000,$2B00,$3600,$4100,$4C00,$5700,$6200
assert pc() <= $E0E000

; File slots keep their own level. Only the four-byte palette loads change.
org $9BF086
    jsl FileSwordColor
    nop #3
org $9BF0AE
    jsl FileShieldColor
    nop #3
org $E0E000
FileSwordColor:
    lda.l !pref+1
    jsr FileGearColor
    sta.l $7EC432,x
    rtl
FileShieldColor:
    lda.l !pref+2
    jsr FileGearColor
    sta.l $7EC438,x
    rtl
FileGearColor:
    phx
    and.w #7
    asl #6
    pha
    tya
    clc
    adc $01,s
    tax
    pla
    lda.l $E0E100-$0418,x
    plx
    rts
assert pc() <= $E0E100
org $E0E100
    incbin "filegear.bin"
