; Full edition. Suspend the module dispatcher only on a stable file list
; or inventory. No IRQ, HDMA, map movement or object updates while open.
!cheats = $701FE2
!tab = $7F1A40
!row = $7F1A41
!look = $7F1A42
!held = $7F1A44
!step = $7F1A46
!old = $7F1A48
!bits = $7F1A49
!index = $7F1A4A

incsrc "appearance.asm"
org $808056
    jsl DashDispatch

org $E08000
DashDispatch:
    php
    sep #$30
    lda $10
    bne .live
    sta.l !cheats             ; clear on title/reset, outside all save records
    jsr ValidateStyle
    bra .normal
.live:
    cmp #$01
    bne .pause
    lda $11
    cmp #$05
    bne .normal
    lda $F6
    bit #$40
    beq .normal
    bra .first
.pause:
    cmp #$0E
    bne .play
    lda $11
    cmp #1
    bne .normal
    lda.w $0200
    cmp #3
    beq .ready
    cmp #4
    bne .normal
.ready:
    lda $F6
    bit #$60
    bne .first
    bit #$10
    beq .normal
    lda #3
    bra .show
.first:
    lda #1
.show:
    sta.l !tab
    jsr Dashboard
    bra .normal
.play:
    cmp #7
    beq .apply
    cmp #9
    bne .normal
.apply:
    lda $11
    bne .normal
    lda.l !cheats
    beq .normal
    jsr DashRefill
.normal:
    lda $10
    cmp #$0E
    bne .stock
    lda $11
    cmp #1
    bne .stock
    plp
    jsl $8080B5
    lda $17
    cmp #1
    bne .done
    lda.w $0116
    cmp #$22
    bne .done
    jsr DressInventory
.done:
    rtl
.stock:
    plp
    jml $8080B5

DashRefill:
    ; Refresh only when the value actually changes. Do not write SRAM
    ; inventory records, grant upgrades, or change event flags.
    phx
    phy
    ldy #0
    bit #1
    beq .magic
    stz.w $0373
    lda.l $7EF36C
    cmp.l $7EF36D
    beq .magic
    sta.l $7EF36D
    iny
.magic:
    lda.l !cheats
    bit #2
    beq .cash
    lda #$80
    cmp.l $7EF36E
    beq .cash
    sta.l $7EF36E
    iny
.cash:
    lda.l !cheats
    bit #4
    beq .bombs
    rep #$20
    lda.w #999
    cmp.l $7EF360
    bne .set
    cmp.l $7EF362
    beq .same
.set:
    sta.l $7EF360
    sta.l $7EF362
    iny
.same:
    sep #$20
.bombs:
    lda.l !cheats
    bit #8
    beq .arrows
    lda.l $7EF370
    and #7
    tax
    lda.l $8DDB48,x
    cmp.l $7EF343
    beq .arrows
    sta.l $7EF343
    iny
.arrows:
    lda.l !cheats
    bit #16
    beq .draw
    lda.l $7EF371
    and #7
    tax
    lda.l $8DDB58,x
    cmp.l $7EF377
    beq .draw
    sta.l $7EF377
    iny
.draw:
    cpy #0
    beq .done
    jsl $8DFA58
    sep #$30
.done:
    ply
    plx
    rts

Dashboard:
    phb
    ; E0 is ROM-only. Use an I/O mirror for absolute register accesses.
    lda.b #$80
    pha
    plb
    sei
    lda #1
    sta.w $4200
    jsr DashBlank
    stz.w $420C
    lda.b #$80
    sta.w $2100
    sta.w $2115
    rep #$10
    ; Borrow the text buffer and the sprite decompression scratch space.
    ; $7F2000..3FFF (dungeon attributes) and the main WRAM stay live.
    ldx.w #$6000
    ldy.w #$1200
    jsr DashRead
    ldx.w #$7000
    ldy.w #$4000
    jsr DashRead
    stz.w $2121
    ldx.w #$3B80
    stx.w $4300
    ldx.w #$1A00
    stx.w $4302
    ldx.w #64
    stx.w $4305
    lda #1
    sta.w $420B
    stz.w $2130
    stz.w $2131
    stz.w $212D
    stz.w $212E
    stz.w $212F
    lda #4
    sta.w $212C
    stz.w $2111
    stz.w $2111
    lda #$FF
    sta.w $2112
    sta.w $2112
    lda.l !skinPref+1
    cmp #$A5
    bne .default
    lda.l !skinPref
    cmp.l !skinCountWord
    bcc .valid
.default:
    lda #0
.valid:
    sta.l !look
    sta.l !old
    jsr LoadDraft
    lda #0
    sta.l !row
    lda.l !cheats
    and #31
    sta.l !bits
    rep #$20
    lda.w #$FFFF
    sta.l !held
    sep #$20
.page:
    jsr DashLoad
.wait:
    jsr DashBlank
    rep #$20
    lda.w $4218
    eor.l !held
    and.w $4218
    sta.l !step
    lda.w $4218
    sta.l !held
    lda.l !step
    sep #$20
    ora.l !step+1
    beq .wait
    lda.l !step+1
    bit #$90                 ; B or Start cancels an unconfirmed skin.
    beq .check
    lda.l !old
    sta.l !look
    jmp .leave
.check:
    lda.l !step
    bit #$20                 ; L advances along the RTL tab strip
    beq .prev
    lda.l !tab
    inc
    cmp #4
    bcc .switch
    jmp .leave
.prev:
    bit #$10
    beq .buttons
    lda.l !tab
    dec
    beq .leave_jump
.switch:
    sta.l !tab
    jsr LoadDraft
    jmp .page
.leave_jump:
    jmp .leave
.buttons:
    lda.l !tab
    cmp #2
    beq .skin
    cmp #1
    bne .wait
    lda.l !step+1
    bit #$40
    beq .up
    lda #0
    sta.l !bits
    bra .redraw
.up:
    bit #8
    beq .down
    lda.l !row
    bne .dec
    lda #5
.dec:
    dec
    bra .cursor
.down:
    bit #4
    beq .toggle
    lda.l !row
    inc
    cmp #5
    bcc .cursor
    lda #0
.cursor:
    sta.l !row
    bra .redraw
.toggle:
    lda.l !step
    bpl .again
    rep #$20
    lda.l !row
    and.w #$FF
    tax
    sep #$20
    lda.l DashMasks,x
    eor.l !bits
    sta.l !bits
.redraw:
    jsr DashToggles
.again:
    jmp .wait
.skin:
    jsr StyleButtons
    lda.l !saved
    beq .again
.leave:
    jsr DashRestore
    sep #$30
    plb
    lda.l !bits
    sta.l !cheats
    lda.l !saved
    beq .input
    lda.l !look
    sta.l !skinPref
    lda #$A5
    sta.l !skinPref+1
    lda $10
    cmp #1
    bne .game
    jsl $9BEF96
    bra .recolor
.game:
    jsr StyleRefresh
.recolor:
    sep #$30
    inc $15
.input:
    stz $F0
    stz $F2
    stz $F4
    stz $F6
    lda.l !held
    sta $FA
    lda.l !held+1
    sta $F8
    ; Resume on the next VBlank, restoring native PPU shadows via NMI.
    lda.w $4210
    lda #$81
    sta.w $4200
    rts

DashMasks:
    db 1,2,4,8,16

DashBlank:
    bit.w $4212
    bmi DashBlank
.next:
    bit.w $4212
    bpl .next
    ; Automatic controller reads take 4224 master clocks.
    lda #$40
.delay:
    dec
    bne .delay
.busy:
    lda.w $4212
    and #1
    bne .busy
    rts

DashRead:
    stx.w $2116
    lda.w $213A  ; prime the read latch and increment the word address
    sty.w $4302
    ldy.w #$3981
    sty.w $4300
    lda #$7F
    sta.w $4304
    ldy.w #$0800
    cpx.w #$6000
    beq .do
    ldy.w #$1800
.do:
    sty.w $4305
    lda #1
    sta.w $420B
    rts

DashRestore:
    lda #$80
    sta.w $2100
    lda #$7F
    sta.w $4304
    ldx.w #$1801
    stx.w $4300
    ldx.w #$6000
    stx.w $2116
    ldx.w #$1200
    stx.w $4302
    ldx.w #$0800
    stx.w $4305
    lda #1
    sta.w $420B
    ldx.w #$7000
    stx.w $2116
    ldx.w #$4000
    stx.w $4302
    ldx.w #$1800
    stx.w $4305
    sta.w $420B
    stz.w $2121
    ldx.w #$2200
    stx.w $4300
    ldx.w #$1A00
    stx.w $4302
    ldx.w #64
    stx.w $4305
    sta.w $420B
    rts

DashLoad:
    lda #$80
    sta.w $2100
    lda.l !tab
    cmp #2
    beq .model
    lsr
    bra .got
.model:
    jsr StylePage
.got:
    sta.l !index
    lsr
    lsr
    clc
    adc #$E1
    sta.w $4304
    ldx.w #$1801
    stx.w $4300
    ldx.w #$7000
    stx.w $2116
    lda.l !index
    and #3
    asl #5
    ora #$80
    sta.w $4303
    stz.w $4302
    ldx.w #$1800
    stx.w $4305
    lda #1
    sta.w $420B
    lda.l !tab
    cmp #1
    bne .map
    jsr DashToggles
    bra .pal
.map:
    jsr DashMap
.pal:
    jsr DashPalette
    jsr DashBlank
    lda #$0F
    sta.w $2100
    rts

DashPalette:
    stz.w $2121
    ldx.w #$2200
    stx.w $4300
    lda.l !index
    cmp #2
    bcc .menu
    cmp #24
    bcs .standard
    lda.l !draft+3
    asl #5
    clc
    adc.l !look
    rep #$20
    and.w #255
    asl #6
    ora.w #$8000
    sta.w $4302
    sep #$20
    lda #$D9
    bra .bank
.menu:
    lda.l !pref+8
    and #7
    asl
    clc
    adc.l !index
    rep #$20
    and.w #255
    asl #6
    clc
    adc.w #MenuThemes
    bra .point
.standard:
    rep #$20
    lda.l !index
    and.w #$FF
    asl #6
    clc
    adc.w #DashColors
.point:
    sta.w $4302
    sep #$20
    lda.b #DashColors>>16
.bank:
    sta.w $4304
    ldx.w #64
    stx.w $4305
    lda #1
    sta.w $420B
    rts

; One VBlank per preview. Keep the screen on throughout.
DashPreview:
    jsr StylePage
    sta.l !index
    lsr
    lsr
    clc
    adc #$E1
    sta.w $4304
    lda.l !index
    and #3
    asl #5
    ora #$8A
    sta.w $4303
    stz.w $4302
    ldx.w #$1801
    stx.w $4300
    ldx.w #$7500
    stx.w $2116
    ldx.w #$0800
    stx.w $4305
    lda #1
    sta.w $420B
    lda.l !index
    and #3
    asl #5
    ora #$99
    sta.w $4303
    lda #$40
    sta.w $4302
    ldx.w #$60A0
    stx.w $2116
    ldx.w #$0480
    stx.w $4305
    lda #1
    sta.w $420B
    jmp DashPalette

DashToggles:
    ldx.w #$1801
    stx.w $4300
    lda.l !row
    asl
    clc
    adc #$E7
    sta.w $4304
    lda.l !bits
    bit #$10
    beq .lo
    inc.w $4304
.lo:
    and #$0F
    asl #3
    ora #$80
    sta.w $4303
    stz.w $4302
DashMap:
    ldx.w #$6000
    stx.w $2116
    ldx.w #$0800
    stx.w $4305
    lda #1
    sta.w $420B
    rts

assert pc() <= $E0A000

; Decorate the native 24-slot menu in main time, before the stock map DMA.
; Keep the native ownership, cursor movement, and bottom captions intact.
DressInventory:
    rep #$30
    ldx.w #54
.head:
    lda.l DashHeader,x
    sta.w $11C4,x
    lda.l DashHeader+56,x
    sta.w $1204,x
    dex
    dex
    bpl .head
    ldx.w #2
.button:
    lda.l DashHeader+112,x
    sta.w $12AE,x
    lda.l DashHeader+116,x
    sta.w $12EE,x
    dex
    dex
    bpl .button
    lda.w $0202
    and.w #$FF
    beq .empty
    cmp.w #25
    bcs .empty
    dec
    asl
    tax
    lda.l DashHeader+128,x
    tax
    lda.w $12C6,x
    sta.w $12B4
    lda.w $12C8,x
    sta.w $12B6
    lda.w $1306,x
    sta.w $12F4
    lda.w $1308,x
    sta.w $12F6
.empty:
    ldx.w #46
.cells:
    lda.l DashHeader+128,x
    tay
    lda.w $12C6,y
    cmp.w #$20F5
    bne .skip
    lda.w $12C8,y
    cmp.w #$20F5
    bne .skip
    lda.l DashHeader+120
    sta.w $12C6,y
    lda.l DashHeader+122
    sta.w $12C8,y
    lda.l DashHeader+124
    sta.w $1306,y
    lda.l DashHeader+126
    sta.w $1308,y
.skip:
    dex
    dex
    bpl .cells
    sep #$30
    rts
DashHeader:
    incbin "inventory.bin"
assert pc() <= $E0A000
