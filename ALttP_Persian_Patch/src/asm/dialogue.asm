lorom

; Match the bank used by the displaced graphics calls. The low-bank
; mirrors cost extra cycles under Redux and delay the title music.
if !redux
    !romMirror = $800000
else
    !romMirror = $000000
endif

!formsOut = $7F11E0
!nameBytes = $7F11EC
!panelFill = $7F11EE
!columnInk = $7F11F0

; Verified hook sites in the headerless USA 1.0 image.
org $8EC4E2
    jml LoadMessage
    nop
org $8EC984
    jml DispatchMessage
    nop
org $8ECAB8
    jml DrawMessage
    nop

; Native VWF still draws the choice cursor and symbolic inscriptions.
; Composite its ink onto the same background as the authored Persian lines.
org $8ECC19
    jsl StoreNativeInk
org $8ECC26
    jsl StoreNativeInk
org $8ECCB7
    jsl StoreNativeInk
org $8ECCC4
    jsl StoreNativeInk
org $8ECC40
    jsl StoreNativeInkSpill
org $8ECCDE
    jsl StoreNativeInkSpill

org $8ED1F9
    jml InitializeDialoguePanel
org $8ED03C
    jml ScrollDialoguePanel
org $8ED387
    dw $39FE             ; Last interior column uses the extra panel tile.
org $808D03
    dw $07F0             ; Include the panel tile in the dialogue upload.

org $A08000

; A and X are 16-bit. For a translated dialogue ID, return its record
; address in A, and the index into the 4-byte pointer table in X.
; Zero is an untranslated ID. Keep the table in the code bank.
FindMessage:
    lda.w $1CF0
    cmp.w #397
    bcs .missing
    asl
    asl
    tax
    lda.l DialogueTable,x
    rts
.missing:
    lda.w #0
    rts

LoadMessage:
    rep #$30
    jsr FindMessage
    beq .original
    jsr PrepareDialogueName
    jsr FindMessage
    sta $04
    lda.l DialogueTable+2,x
    sta $06
    lda [$04]            ; First word in the record points at its script.
    sta $04
    jml $8EC4F8         ; Continue through the stock command preprocessor.
.original:
    lda.w $1CF0
    jml $8EC4E7

DispatchMessage:
    rep #$30
    jsr FindMessage
    beq .original
    jml $8EC9DD         ; Skip Latin wrapping, retain the command dispatcher.
.original:
    lda.w $1CDD
    jml $8EC989

DrawMessage:
    rep #$30
    jsr FindMessage
    bne .translated
    sep #$20
    ldx.w $1CD9
    jml $8ECABD

.translated:
    sta $00
    lda.l DialogueTable+2,x
    sta $02

    ldx.w $1CD9
    lda.l $7F1200,x
    and.w #$00FF
    asl
    inc
    inc
    tay
    lda [$00],y          ; Read this token's per-message line pointer.
    sta $00
    lda [$00]            ; Leftmost occupied column, expressed in bytes.
    sta $04
    ldy.w #2
    lda [$00],y
    sta $0A
    stz $0E
    bmi .padding_done
    lda.l !nameBytes
    bne .has_name_width
    lda.w #2             ; Keep one blank cell if the slot has no name.
.has_name_width:
    eor.w #$FFFF
    sec
    adc.w #12
    asl
    asl
    asl
    sta $0E              ; Empty columns in the reserved name field.
.padding_done:
    lda $04
    clc
    adc $0E
    sta $0C              ; Leftmost destination column after closing the gap.

    ldx.w $0722
    lda.l LineOffsets,x
    sta $06
    lda.w $0724
    beq .clear_row
    jmp .draw_column
.clear_row:

    ; Reset this line once. Some scripts explicitly reuse an occupied row.
    lda.w #$0150
    sta.w $0724          ; Next column starts just to the left of this offset.
    ldx $06
    ldy.w #$02A0
    lda.l !panelFill
.clear:
    sta.l $7F0000,x
    inx
    inx
    dey
    dey
    bne .clear

.draw_column:
    lda.w $0724
    sec
    sbc.w #16
    sta.w $0724
    lda $0A
    bpl .name_field
    jmp .static
.name_field:
    sec
    sbc.w $0724
    bcc .static
    pha
    clc
    adc $0E
    cmp.w #96
    bcs .suffix
    pla
    lsr
    lsr
    lsr
    tax
    lda.l !formsOut,x
    jsr CopyDynamicColumn
    bra .column_done

.suffix:
    pla
    lda.w $0724
    sec
    sbc $0E
    bra .offset
.static:
    lda.w $0724
.offset:
    pha
    lsr
    lsr
    lsr
    lsr
    clc
    adc.w #4
    tay
    lda [$00],y
    and.w #$00FF
    cmp.w #4
    bcs .bitmap
    sta $08
    and.w #1
    beq .low_digit
    ; The original selector addresses a packed BCD nibble, odd = high.
    lda $08
    lsr
    tax
    lda.w $1CF2,x
    lsr
    lsr
    lsr
    lsr
    bra .digit
.low_digit:
    lda $08
    lsr
    tax
    lda.w $1CF2,x
.digit:
    and.w #15
    cmp.w #10
    bcc .valid_digit
    lda.w #0
.valid_digit:
    clc
    adc.w #$0170
    tax
    pla
    txa
    jsr CopyDynamicColumn
    bra .column_done
.bitmap:
    pla
    sec
    sbc $04
    asl                  ; Each column contains two interleaved tiles.
    clc
    adc.w #26
    tay
    jsr CopyColumn
.column_done:
    lda.l !columnInk
    and.w #$FF00
    beq .silent
    sep #$20
    lda.w $012F
    bne .voice_done
    lda.b #$0C            ; The stock VWF character sound.
    sta.w $012F
.voice_done:
    rep #$20
.silent:
    lda.w $0724
    cmp $0C
    beq .complete
    lda.w $1CD6
    and.w #$00FF
    bne .delay
    jmp .draw_column      ; Speed zero displays the entire line in this frame.

.complete:
    stz.w $0720
    stz.w $0724
    inc.w $1CD9          ; Leave the token active until the last column.
.delay:
    sep #$30
    jml $8ECAD8

CopyDynamicColumn:
    asl
    asl
    asl
    asl
    asl
    tay
    lda $00
    pha
    lda $02
    pha
    lda.w #NameDialogueTiles
    sta $00
    lda.w #NameDialogueTiles>>16
    sta $02
    jsr CopyColumn
    pla
    sta $02
    pla
    sta $00
    rts


CopyColumn:
    lda.w #0
    sta.l !columnInk
    lda.w $0724
    clc
    adc $06
    tax
    phx
    jsr CopyTile
    pla
    clc
    adc.w #$0150
    tax
    jmp CopyTile

CopyTile:
    lda.l !panelFill
    sta $08
.loop:
    lda [$00],y
    ora.l !columnInk
    sta.l !columnInk
    lda [$00],y
    xba
    eor.w #$00FF
    and $08             ; Fill pixels outside the ink with palette color 1.
    ora [$00],y
    sta.l $7F0000,x
    inx
    inx
    iny
    iny
    txa
    and.w #15
    bne .loop
    rts

InitializeDialoguePanel:
    phb
    lda.b #$7F
    pha
    plb
    rep #$30
    lda.l $001CD4
    and.w #$00FF
    cmp.w #2            ; Keep deliberately frameless captions clear.
    bcs .clear
    lda.w #$00FF
    bra .fill
.clear:
    lda.w #0
.fill:
    sta.l !panelFill
    ldx.w #$07EE
.word:
    sta.w $0000,x
    dex
    dex
    bpl .word
    jml $8ED223

ScrollDialoguePanel:
    lda.l !panelFill
    ldx.w #$07DE
.row:
    sta.w $0000,x
    pha
    txa
    sec
    sbc.w #16
    tax
    pla
    cpx.w #$068E
    bne .row
    jml $8ED07B

StoreNativeInk:
    sta.l $7F0001,x
    lda.l !panelFill
    beq .done
    lda.l $7F0001,x
    eor.b #$FF
    sta.l $7F0000,x
.done:
    rtl

StoreNativeInkSpill:
    pha
    lda.l !panelFill
    beq .clear
    pla
    and.w #$FF00
    pha
    xba
    eor.w #$00FF
    and.w #$00FF
    ora $01,s
    sta.l $7F0000,x
    pla
    rtl
.clear:
    pla
    sta.l $7F0000,x
    rtl

LineOffsets:
    dw $0000,$02A0,$0540

assert pc() <= $A08800
org $A08800
DialogueTable:
    incbin "table.bin"

incsrc "hud.asm"
incsrc "names.asm"
incsrc "menus.asm"
incsrc "screens.asm"

incsrc "quality.asm"
if !redux
    incsrc "skins.asm"
endif

if !full
    incsrc "dashboard.asm"
    incsrc "name_entry.asm"
endif
