; The native file list installs its skin prompt after the game's first
; keyboard upload. Load the complete name screen once, in module 04:02,
; while the PPU is still blank. The stock save and validation code stays.
org $8CD928
    jml EnterNamePage
org $8CDC7F
    jml LeaveNamePage

org $F18000
EnterNamePage:
    stz.w $0128
    stz.w $0630
    stz.w $0631
    stz.w $0B11            ; Previously the carousel's vertical coordinate.
    stz.w $0B13
    lda #4
    sta $1C                ; Only BG3, no sprites over Persian letters.
    lda #$80
    sta.w $2100
    sta.w $2115
    rep #$10
    ldx.w #$1801
    stx.w $4300
    lda.b #EntryData>>16
    sta.w $4304
    ldx.w #EntryData
    stx.w $4302
    ; Split at the physical VRAM wrap for emulator and console parity.
    ldx.w #$7C00
    stx.w $2116
    ldx.w #$0800
    stx.w $4305
    lda #1
    sta.w $420B
    ldx.w #$0000
    stx.w $2116
    ldx.w #$2000
    stx.w $4305
    sta.w $420B
    ldx.w #$6000
    stx.w $2116
    ldx.w #$0800
    stx.w $4305
    sta.w $420B
    ; Only change CGRAM. File selection restores its own WRAM palette.
    stz.w $2121
    ldx.w #$2200
    stx.w $4300
    ldx.w #64
    stx.w $4305
    sta.w $420B
    sep #$10
    inc $11
    lda #$0F
    sta $13
    stz.w $0710
    rtl

LeaveNamePage:
    lda #$15
    sta $1C
    lda #$FF
    sta.w $0128
    jml $8CDC84

; Two groups of three native stripe commands per key transition.
; The previous selection uses the neutral palette, the next one uses mint.
NameKeyFocus:
    rep #$30
    lda.w $0B11
    and.w #31
    asl #6
    tax
    ldy.w #0
.clear:
    lda.l EntryKeys,x
    sta.w $1002,y
    inx
    inx
    iny
    iny
    cpy.w #36
    bne .clear
    lda.w $0B15
    and.w #3
    asl #3
    sta $00
    lda.w $0B10
    and.w #7
    ora $00
    sep #$20
    sta.w $0B11
    rep #$20
    asl #6
    tax
.focus:
    lda.l EntryKeys+$0800,x
    sta.w $1002,y
    inx
    inx
    iny
    iny
    cpy.w #72
    bne .focus
    lda.w #$FFFF
    sta.w $104A
    sep #$30
    lda #1
    sta $14
    rtl

; Append the logical length meter and six connected 16x24 cells to the
; same transfer as the cursor. A lam-alef still counts as two inputs.
NamePreview:
    lda.w $0B12
    and.w #7
    asl #6
    tax
    ldy.w #0
.meter:
    lda.l EntryMeters,x
    sta.w $104A,y
    inx
    inx
    iny
    iny
    cpy.w #48
    bne .meter
    lda.w #$AF60          ; BG3 $60AF/$60CF/$60EF, 12 tiles wide
    sta.w $107A
    lda.w #$CF60
    sta.w $1096
    lda.w #$EF60
    sta.w $10B2
    lda.w #$1700
    sta.w $107C
    sta.w $1098
    sta.w $10B4
    lda.w #$FFFF
    sta.w $10CE
    lda.l !nameBytes
    bne .glyphs
    ldx.w #22
.prompt:
    lda.l EntryEmpty,x
    sta.w $107E,x
    lda.l EntryEmpty+24,x
    sta.w $109A,x
    lda.l EntryEmpty+48,x
    sta.w $10B6,x
    dex
    dex
    bpl .prompt
    rtl
.glyphs:
    ldx.w #0
    ldy.w #20
.next:
    phx
    lda.l !formsOut,x
    asl #4
    tax
    lda.l EntryForms,x
    sta.w $107E,y
    lda.l EntryForms+2,x
    sta.w $1080,y
    lda.l EntryForms+4,x
    sta.w $109A,y
    lda.l EntryForms+6,x
    sta.w $109C,y
    lda.l EntryForms+8,x
    sta.w $10B6,y
    lda.l EntryForms+10,x
    sta.w $10B8,y
    plx
    inx
    inx
    dey #4
    cpx.w #12
    bne .next
    rtl

assert pc() <= $F19000
org $F19000
EntryData:
    incbin "entry.bin"
assert pc() == $F1DA48
EntryKeys = $F19000+$3040
EntryMeters = $F19000+$4040
EntryForms = $F19000+$4200
EntryEmpty = $F19000+$4A00
