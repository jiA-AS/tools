`timescale 1ns / 1ps
`default_nettype none

module st7789_spi_lcd #(
    parameter integer CLK_HZ = 50000000,
    parameter integer SPI_HALF_CYCLES = 2,
    parameter integer FRAME_GAP_MS = 40
) (
    input  wire clk,
    input  wire rst_n,
    input  wire [2:0] selected_field,
    input  wire mode_am,
    input  wire [5:0] carrier_mhz,
    input  wire [3:0] amplitude_step,
    input  wire [2:0] am_depth_step,
    input  wire [2:0] delay_step,
    input  wire [3:0] attenuation_step,
    input  wire [2:0] phase_step,
    output wire lcd_scl,
    output wire lcd_sda,
    output wire lcd_res,
    output wire lcd_dc,
    output wire lcd_cs,
    output wire lcd_blk,
    output wire busy,
    output reg  init_done,
    output reg  frame_done
);

    localparam integer LCD_W = 240;
    localparam integer LCD_H = 320;
    localparam integer MS_TICKS = CLK_HZ / 1000;
    localparam integer INIT_LEN = 75;
    localparam integer FRAME_GAP_TICKS = MS_TICKS * FRAME_GAP_MS;

    localparam [3:0]
        ST_RESET_LOW  = 4'd0,
        ST_RESET_HIGH = 4'd1,
        ST_INIT_SEND  = 4'd2,
        ST_INIT_DELAY = 4'd3,
        ST_WIN_SEND   = 4'd4,
        ST_PIX_START  = 4'd5,
        ST_PIX_HI     = 4'd6,
        ST_PIX_LO     = 4'd7,
        ST_FRAME_GAP  = 4'd8;

    reg [3:0] state = ST_RESET_LOW;
    reg [31:0] delay_cnt = 32'd0;
    reg [7:0] init_idx = 8'd0;
    reg [3:0] win_idx = 4'd0;
    reg [8:0] x = 9'd0;
    reg [8:0] y = 9'd0;
    reg [15:0] pixel = 16'h0000;
    reg sclk_r = 1'b0;
    reg sda_r = 1'b0;
    reg dc_r = 1'b1;
    reg cs_r = 1'b1;
    reg res_r = 1'b0;
    reg blk_r = 1'b0;

    reg tx_active = 1'b0;
    reg tx_start = 1'b0;
    reg tx_dc = 1'b1;
    reg [7:0] tx_byte = 8'h00;
    reg [7:0] shifter = 8'h00;
    reg [2:0] bit_idx = 3'd7;
    reg [15:0] half_cnt = 16'd0;
    reg tx_done = 1'b0;
    reg phase_high = 1'b0;

    assign lcd_scl = sclk_r;
    assign lcd_sda = sda_r;
    assign lcd_dc  = dc_r;
    assign lcd_cs  = cs_r;
    assign lcd_res = res_r;
    assign lcd_blk = blk_r;
    assign busy = (state != ST_FRAME_GAP) || tx_active;

    wire [10:0] amplitude_mv = (amplitude_step + 11'd1) * 11'd100;
    wire [10:0] depth_pct = 11'd30 + am_depth_step * 11'd10;
    wire [10:0] delay_ns = 11'd50 + delay_step * 11'd30;
    wire [10:0] attenuation_db = attenuation_step * 11'd2;
    wire [10:0] phase_deg = phase_step * 11'd30;

    function [16:0] init_word;
        input [7:0] idx;
        begin
            case (idx)
                8'd0:  init_word = {1'b0, 8'h11, 8'd100};
                8'd1:  init_word = {1'b0, 8'h36, 8'd0};
                8'd2:  init_word = {1'b1, 8'h00, 8'd0};
                8'd3:  init_word = {1'b0, 8'h3A, 8'd0};
                8'd4:  init_word = {1'b1, 8'h05, 8'd0};
                8'd5:  init_word = {1'b0, 8'hB2, 8'd0};
                8'd6:  init_word = {1'b1, 8'h0C, 8'd0};
                8'd7:  init_word = {1'b1, 8'h0C, 8'd0};
                8'd8:  init_word = {1'b1, 8'h00, 8'd0};
                8'd9:  init_word = {1'b1, 8'h33, 8'd0};
                8'd10: init_word = {1'b1, 8'h33, 8'd0};
                8'd11: init_word = {1'b0, 8'hB7, 8'd0};
                8'd12: init_word = {1'b1, 8'h35, 8'd0};
                8'd13: init_word = {1'b0, 8'hBB, 8'd0};
                8'd14: init_word = {1'b1, 8'h35, 8'd0};
                8'd15: init_word = {1'b0, 8'hC0, 8'd0};
                8'd16: init_word = {1'b1, 8'h2C, 8'd0};
                8'd17: init_word = {1'b0, 8'hC2, 8'd0};
                8'd18: init_word = {1'b1, 8'h01, 8'd0};
                8'd19: init_word = {1'b0, 8'hC3, 8'd0};
                8'd20: init_word = {1'b1, 8'h13, 8'd0};
                8'd21: init_word = {1'b0, 8'hC4, 8'd0};
                8'd22: init_word = {1'b1, 8'h20, 8'd0};
                8'd23: init_word = {1'b0, 8'hC6, 8'd0};
                8'd24: init_word = {1'b1, 8'h0F, 8'd0};
                8'd25: init_word = {1'b0, 8'hCA, 8'd0};
                8'd26: init_word = {1'b1, 8'h0F, 8'd0};
                8'd27: init_word = {1'b0, 8'hC8, 8'd0};
                8'd28: init_word = {1'b1, 8'h08, 8'd0};
                8'd29: init_word = {1'b0, 8'h55, 8'd0};
                8'd30: init_word = {1'b1, 8'h90, 8'd0};
                8'd31: init_word = {1'b0, 8'hD0, 8'd0};
                8'd32: init_word = {1'b1, 8'hA4, 8'd0};
                8'd33: init_word = {1'b1, 8'hA1, 8'd0};
                8'd34: init_word = {1'b0, 8'hE0, 8'd0};
                8'd35: init_word = {1'b1, 8'hD0, 8'd0};
                8'd36: init_word = {1'b1, 8'h00, 8'd0};
                8'd37: init_word = {1'b1, 8'h06, 8'd0};
                8'd38: init_word = {1'b1, 8'h09, 8'd0};
                8'd39: init_word = {1'b1, 8'h0B, 8'd0};
                8'd40: init_word = {1'b1, 8'h2A, 8'd0};
                8'd41: init_word = {1'b1, 8'h3C, 8'd0};
                8'd42: init_word = {1'b1, 8'h55, 8'd0};
                8'd43: init_word = {1'b1, 8'h4B, 8'd0};
                8'd44: init_word = {1'b1, 8'h08, 8'd0};
                8'd45: init_word = {1'b1, 8'h16, 8'd0};
                8'd46: init_word = {1'b1, 8'h14, 8'd0};
                8'd47: init_word = {1'b1, 8'h19, 8'd0};
                8'd48: init_word = {1'b1, 8'h20, 8'd0};
                8'd49: init_word = {1'b0, 8'hE1, 8'd0};
                8'd50: init_word = {1'b1, 8'hD0, 8'd0};
                8'd51: init_word = {1'b1, 8'h00, 8'd0};
                8'd52: init_word = {1'b1, 8'h06, 8'd0};
                8'd53: init_word = {1'b1, 8'h09, 8'd0};
                8'd54: init_word = {1'b1, 8'h0B, 8'd0};
                8'd55: init_word = {1'b1, 8'h29, 8'd0};
                8'd56: init_word = {1'b1, 8'h36, 8'd0};
                8'd57: init_word = {1'b1, 8'h54, 8'd0};
                8'd58: init_word = {1'b1, 8'h4B, 8'd0};
                8'd59: init_word = {1'b1, 8'h0D, 8'd0};
                8'd60: init_word = {1'b1, 8'h16, 8'd0};
                8'd61: init_word = {1'b1, 8'h14, 8'd0};
                8'd62: init_word = {1'b1, 8'h21, 8'd0};
                8'd63: init_word = {1'b1, 8'h20, 8'd0};
                8'd64: init_word = {1'b0, 8'h21, 8'd0};
                8'd65: init_word = {1'b0, 8'h2A, 8'd0};
                8'd66: init_word = {1'b1, 8'h00, 8'd0};
                8'd67: init_word = {1'b1, 8'h00, 8'd0};
                8'd68: init_word = {1'b1, 8'h00, 8'd0};
                8'd69: init_word = {1'b1, 8'hEF, 8'd0};
                8'd70: init_word = {1'b0, 8'h2B, 8'd0};
                8'd71: init_word = {1'b1, 8'h00, 8'd0};
                8'd72: init_word = {1'b1, 8'h00, 8'd0};
                8'd73: init_word = {1'b1, 8'h01, 8'd0};
                8'd74: init_word = {1'b1, 8'h3F, 8'd0};
                8'd75: init_word = {1'b0, 8'h29, 8'd120};
                default: init_word = {1'b1, 8'h00, 8'd0};
            endcase
        end
    endfunction

    function [8:0] win_word;
        input [3:0] idx;
        begin
            case (idx)
                4'd0:  win_word = {1'b0, 8'h2A};
                4'd1:  win_word = {1'b1, 8'h00};
                4'd2:  win_word = {1'b1, 8'h00};
                4'd3:  win_word = {1'b1, 8'h00};
                4'd4:  win_word = {1'b1, 8'hEF};
                4'd5:  win_word = {1'b0, 8'h2B};
                4'd6:  win_word = {1'b1, 8'h00};
                4'd7:  win_word = {1'b1, 8'h00};
                4'd8:  win_word = {1'b1, 8'h01};
                4'd9:  win_word = {1'b1, 8'h3F};
                4'd10: win_word = {1'b0, 8'h2C};
                default: win_word = {1'b1, 8'h00};
            endcase
        end
    endfunction

    function [7:0] line0_char;
        input [4:0] idx;
        begin
            case (idx)
                5'd0: line0_char = "H";
                5'd1: line0_char = "X";
                5'd2: line0_char = "7";
                5'd3: line0_char = "A";
                5'd4: line0_char = "7";
                5'd5: line0_char = "5";
                5'd6: line0_char = " ";
                5'd7: line0_char = "S";
                5'd8: line0_char = "T";
                5'd9: line0_char = "7";
                5'd10: line0_char = "7";
                5'd11: line0_char = "8";
                5'd12: line0_char = "9";
                default: line0_char = " ";
            endcase
        end
    endfunction

    function [7:0] line1_char;
        input [4:0] idx;
        begin
            case (idx)
                5'd0: line1_char = "A";
                5'd1: line1_char = "B";
                5'd2: line1_char = "C";
                5'd3: line1_char = " ";
                5'd4: line1_char = "X";
                5'd5: line1_char = "Y";
                5'd6: line1_char = "Z";
                5'd7: line1_char = " ";
                5'd8: line1_char = "F";
                5'd9: line1_char = "P";
                5'd10: line1_char = "G";
                5'd11: line1_char = "A";
                default: line1_char = " ";
            endcase
        end
    endfunction

    function [7:0] count_char;
        input [3:0] idx;
        input [15:0] value;
        begin
            case (idx)
                4'd0: count_char = "C";
                4'd1: count_char = "O";
                4'd2: count_char = "U";
                4'd3: count_char = "N";
                4'd4: count_char = "T";
                4'd5: count_char = " ";
                4'd6: count_char = "0" + value[15:12];
                4'd7: count_char = "0" + value[11:8];
                4'd8: count_char = "0" + value[7:4];
                4'd9: count_char = "0" + value[3:0];
                default: count_char = " ";
            endcase
        end
    endfunction

    function [7:0] digit_line_char;
        input [3:0] idx;
        begin
            case (idx)
                4'd0: digit_line_char = "0";
                4'd1: digit_line_char = "1";
                4'd2: digit_line_char = "2";
                4'd3: digit_line_char = "3";
                4'd4: digit_line_char = "4";
                4'd5: digit_line_char = "5";
                4'd6: digit_line_char = "6";
                4'd7: digit_line_char = "7";
                4'd8: digit_line_char = "8";
                4'd9: digit_line_char = "9";
                default: digit_line_char = " ";
            endcase
        end
    endfunction

    function [7:0] decimal_digit;
        input [10:0] value;
        input [1:0] place;
        reg [10:0] reduced;
        begin
            case (place)
                2'd3: reduced = value / 11'd1000;
                2'd2: reduced = value / 11'd100;
                2'd1: reduced = value / 11'd10;
                default: reduced = value;
            endcase
            decimal_digit = "0" + (reduced % 11'd10);
        end
    endfunction

    function [7:0] status_char;
        input [3:0] line_id;
        input [3:0] idx;
        begin
            status_char = " ";
            case (line_id)
                4'd7: begin
                    case (idx)
                        4'd0: status_char = "H";
                        4'd1: status_char = "X";
                        4'd2: status_char = "7";
                        4'd3: status_char = "A";
                        4'd4: status_char = "7";
                        4'd5: status_char = "5";
                        4'd7: status_char = "S";
                        4'd8: status_char = "T";
                        4'd9: status_char = "A";
                        4'd10: status_char = "T";
                        4'd11: status_char = "U";
                        4'd12: status_char = "S";
                        default: status_char = " ";
                    endcase
                end

                4'd0: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd0) ? ">" : " ";
                        4'd2: status_char = "M";
                        4'd3: status_char = "O";
                        4'd4: status_char = "D";
                        4'd5: status_char = "E";
                        4'd11: status_char = mode_am ? "A" : "C";
                        4'd12: status_char = mode_am ? "M" : "W";
                        default: status_char = " ";
                    endcase
                end

                4'd1: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd1) ? ">" : " ";
                        4'd2: status_char = "C";
                        4'd3: status_char = "A";
                        4'd4: status_char = "R";
                        4'd5: status_char = "R";
                        4'd8: status_char = decimal_digit({5'd0, carrier_mhz}, 2'd1);
                        4'd9: status_char = decimal_digit({5'd0, carrier_mhz}, 2'd0);
                        4'd10: status_char = "M";
                        4'd11: status_char = "H";
                        4'd12: status_char = "Z";
                        default: status_char = " ";
                    endcase
                end

                4'd2: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd2) ? ">" : " ";
                        4'd2: status_char = "A";
                        4'd3: status_char = "M";
                        4'd4: status_char = "P";
                        4'd5: status_char = "L";
                        4'd7: status_char = (amplitude_mv >= 11'd1000)
                            ? decimal_digit(amplitude_mv, 2'd3) : " ";
                        4'd8: status_char = decimal_digit(amplitude_mv, 2'd2);
                        4'd9: status_char = decimal_digit(amplitude_mv, 2'd1);
                        4'd10: status_char = decimal_digit(amplitude_mv, 2'd0);
                        4'd11: status_char = "M";
                        4'd12: status_char = "V";
                        default: status_char = " ";
                    endcase
                end

                4'd3: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd3) ? ">" : " ";
                        4'd2: status_char = "D";
                        4'd3: status_char = "E";
                        4'd4: status_char = "P";
                        4'd5: status_char = "T";
                        4'd6: status_char = "H";
                        4'd9: status_char = decimal_digit(depth_pct, 2'd1);
                        4'd10: status_char = decimal_digit(depth_pct, 2'd0);
                        4'd11: status_char = "P";
                        4'd12: status_char = "C";
                        default: status_char = " ";
                    endcase
                end

                4'd4: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd4) ? ">" : " ";
                        4'd2: status_char = "D";
                        4'd3: status_char = "E";
                        4'd4: status_char = "L";
                        4'd5: status_char = "A";
                        4'd6: status_char = "Y";
                        4'd8: status_char = (delay_ns >= 11'd100)
                            ? decimal_digit(delay_ns, 2'd2) : " ";
                        4'd9: status_char = decimal_digit(delay_ns, 2'd1);
                        4'd10: status_char = decimal_digit(delay_ns, 2'd0);
                        4'd11: status_char = "N";
                        4'd12: status_char = "S";
                        default: status_char = " ";
                    endcase
                end

                4'd5: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd5) ? ">" : " ";
                        4'd2: status_char = "A";
                        4'd3: status_char = "T";
                        4'd4: status_char = "T";
                        4'd5: status_char = "E";
                        4'd6: status_char = "N";
                        4'd9: status_char = (attenuation_db >= 11'd10)
                            ? decimal_digit(attenuation_db, 2'd1) : " ";
                        4'd10: status_char = decimal_digit(attenuation_db, 2'd0);
                        4'd11: status_char = "D";
                        4'd12: status_char = "B";
                        default: status_char = " ";
                    endcase
                end

                4'd6: begin
                    case (idx)
                        4'd0: status_char = (selected_field == 3'd6) ? ">" : " ";
                        4'd2: status_char = "P";
                        4'd3: status_char = "H";
                        4'd4: status_char = "A";
                        4'd5: status_char = "S";
                        4'd6: status_char = "E";
                        4'd8: status_char = (phase_deg >= 11'd100)
                            ? decimal_digit(phase_deg, 2'd2) : " ";
                        4'd9: status_char = (phase_deg >= 11'd10)
                            ? decimal_digit(phase_deg, 2'd1) : " ";
                        4'd10: status_char = decimal_digit(phase_deg, 2'd0);
                        4'd11: status_char = "D";
                        4'd12: status_char = "G";
                        default: status_char = " ";
                    endcase
                end

                default: status_char = " ";
            endcase
        end
    endfunction

    function [7:0] ascii_row;
        input [7:0] ch;
        input [3:0] row;
        begin
            case (ch)
                "0": case (row) 4'd3: ascii_row=8'h18; 4'd4: ascii_row=8'h24; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h42; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h24; 4'd13: ascii_row=8'h18; default: ascii_row=8'h00; endcase
                "1": case (row) 4'd3: ascii_row=8'h08; 4'd4: ascii_row=8'h0E; 4'd5: ascii_row=8'h08; 4'd6: ascii_row=8'h08; 4'd7: ascii_row=8'h08; 4'd8: ascii_row=8'h08; 4'd9: ascii_row=8'h08; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h08; 4'd12: ascii_row=8'h08; 4'd13: ascii_row=8'h3E; default: ascii_row=8'h00; endcase
                "2": case (row) 4'd3: ascii_row=8'h3C; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h20; 4'd8: ascii_row=8'h20; 4'd9: ascii_row=8'h10; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h04; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h7E; default: ascii_row=8'h00; endcase
                "3": case (row) 4'd3: ascii_row=8'h3C; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h20; 4'd7: ascii_row=8'h18; 4'd8: ascii_row=8'h20; 4'd9: ascii_row=8'h40; 4'd10: ascii_row=8'h40; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "4": case (row) 4'd3: ascii_row=8'h20; 4'd4: ascii_row=8'h30; 4'd5: ascii_row=8'h28; 4'd6: ascii_row=8'h24; 4'd7: ascii_row=8'h24; 4'd8: ascii_row=8'h22; 4'd9: ascii_row=8'h22; 4'd10: ascii_row=8'h7E; 4'd11: ascii_row=8'h20; 4'd12: ascii_row=8'h20; 4'd13: ascii_row=8'h78; default: ascii_row=8'h00; endcase
                "5": case (row) 4'd3: ascii_row=8'h7E; 4'd4: ascii_row=8'h02; 4'd5: ascii_row=8'h02; 4'd6: ascii_row=8'h02; 4'd7: ascii_row=8'h1A; 4'd8: ascii_row=8'h26; 4'd9: ascii_row=8'h40; 4'd10: ascii_row=8'h40; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "6": case (row) 4'd3: ascii_row=8'h38; 4'd4: ascii_row=8'h24; 4'd5: ascii_row=8'h02; 4'd6: ascii_row=8'h02; 4'd7: ascii_row=8'h1A; 4'd8: ascii_row=8'h26; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h24; 4'd13: ascii_row=8'h18; default: ascii_row=8'h00; endcase
                "7": case (row) 4'd3: ascii_row=8'h7E; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h22; 4'd6: ascii_row=8'h10; 4'd7: ascii_row=8'h10; 4'd8: ascii_row=8'h08; 4'd9: ascii_row=8'h08; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h08; 4'd12: ascii_row=8'h08; 4'd13: ascii_row=8'h08; default: ascii_row=8'h00; endcase
                "8": case (row) 4'd3: ascii_row=8'h3C; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h24; 4'd8: ascii_row=8'h18; 4'd9: ascii_row=8'h24; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h3C; default: ascii_row=8'h00; endcase
                "9": case (row) 4'd3: ascii_row=8'h18; 4'd4: ascii_row=8'h24; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h64; 4'd9: ascii_row=8'h58; 4'd10: ascii_row=8'h40; 4'd11: ascii_row=8'h40; 4'd12: ascii_row=8'h24; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "A": case (row) 4'd3: ascii_row=8'h08; 4'd4: ascii_row=8'h08; 4'd5: ascii_row=8'h18; 4'd6: ascii_row=8'h14; 4'd7: ascii_row=8'h14; 4'd8: ascii_row=8'h24; 4'd9: ascii_row=8'h3C; 4'd10: ascii_row=8'h22; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'hE7; default: ascii_row=8'h00; endcase
                "B": case (row) 4'd3: ascii_row=8'h1F; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h22; 4'd6: ascii_row=8'h22; 4'd7: ascii_row=8'h1E; 4'd8: ascii_row=8'h22; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1F; default: ascii_row=8'h00; endcase
                "C": case (row) 4'd3: ascii_row=8'h7C; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h01; 4'd7: ascii_row=8'h01; 4'd8: ascii_row=8'h01; 4'd9: ascii_row=8'h01; 4'd10: ascii_row=8'h01; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "D": case (row) 4'd3: ascii_row=8'h1F; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h42; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1F; default: ascii_row=8'h00; endcase
                "E": case (row) 4'd3: ascii_row=8'h7F; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h12; 4'd6: ascii_row=8'h12; 4'd7: ascii_row=8'h1E; 4'd8: ascii_row=8'h12; 4'd9: ascii_row=8'h12; 4'd10: ascii_row=8'h02; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h7F; default: ascii_row=8'h00; endcase
                "F": case (row) 4'd3: ascii_row=8'h3F; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h12; 4'd6: ascii_row=8'h12; 4'd7: ascii_row=8'h1E; 4'd8: ascii_row=8'h12; 4'd9: ascii_row=8'h12; 4'd10: ascii_row=8'h02; 4'd11: ascii_row=8'h02; 4'd12: ascii_row=8'h02; 4'd13: ascii_row=8'h07; default: ascii_row=8'h00; endcase
                "G": case (row) 4'd3: ascii_row=8'h3C; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h22; 4'd6: ascii_row=8'h01; 4'd7: ascii_row=8'h01; 4'd8: ascii_row=8'h01; 4'd9: ascii_row=8'h71; 4'd10: ascii_row=8'h21; 4'd11: ascii_row=8'h22; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "H": case (row) 4'd3: ascii_row=8'hE7; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h7E; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'hE7; default: ascii_row=8'h00; endcase
                "L": case (row) 4'd3: ascii_row=8'h07; 4'd4: ascii_row=8'h02; 4'd5: ascii_row=8'h02; 4'd6: ascii_row=8'h02; 4'd7: ascii_row=8'h02; 4'd8: ascii_row=8'h02; 4'd9: ascii_row=8'h02; 4'd10: ascii_row=8'h02; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h7F; default: ascii_row=8'h00; endcase
                "M": case (row) 4'd3: ascii_row=8'hE3; 4'd4: ascii_row=8'h66; 4'd5: ascii_row=8'h66; 4'd6: ascii_row=8'h5A; 4'd7: ascii_row=8'h5A; 4'd8: ascii_row=8'h42; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'hE7; default: ascii_row=8'h00; endcase
                "N": case (row) 4'd3: ascii_row=8'hE3; 4'd4: ascii_row=8'h46; 4'd5: ascii_row=8'h46; 4'd6: ascii_row=8'h4A; 4'd7: ascii_row=8'h4A; 4'd8: ascii_row=8'h52; 4'd9: ascii_row=8'h52; 4'd10: ascii_row=8'h52; 4'd11: ascii_row=8'h62; 4'd12: ascii_row=8'h62; 4'd13: ascii_row=8'h47; default: ascii_row=8'h00; endcase
                "O": case (row) 4'd3: ascii_row=8'h1C; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h41; 4'd6: ascii_row=8'h41; 4'd7: ascii_row=8'h41; 4'd8: ascii_row=8'h41; 4'd9: ascii_row=8'h41; 4'd10: ascii_row=8'h41; 4'd11: ascii_row=8'h41; 4'd12: ascii_row=8'h22; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "P": case (row) 4'd3: ascii_row=8'h3F; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h3E; 4'd9: ascii_row=8'h02; 4'd10: ascii_row=8'h02; 4'd11: ascii_row=8'h02; 4'd12: ascii_row=8'h02; 4'd13: ascii_row=8'h07; default: ascii_row=8'h00; endcase
                "R": case (row) 4'd3: ascii_row=8'h3F; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h3E; 4'd8: ascii_row=8'h12; 4'd9: ascii_row=8'h22; 4'd10: ascii_row=8'h22; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'hE7; default: ascii_row=8'h00; endcase
                "S": case (row) 4'd3: ascii_row=8'h7C; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h02; 4'd7: ascii_row=8'h04; 4'd8: ascii_row=8'h18; 4'd9: ascii_row=8'h20; 4'd10: ascii_row=8'h40; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h3E; default: ascii_row=8'h00; endcase
                "T": case (row) 4'd3: ascii_row=8'h7F; 4'd4: ascii_row=8'h49; 4'd5: ascii_row=8'h08; 4'd6: ascii_row=8'h08; 4'd7: ascii_row=8'h08; 4'd8: ascii_row=8'h08; 4'd9: ascii_row=8'h08; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h08; 4'd12: ascii_row=8'h08; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "U": case (row) 4'd3: ascii_row=8'hE7; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h42; 4'd9: ascii_row=8'h42; 4'd10: ascii_row=8'h42; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h3C; default: ascii_row=8'h00; endcase
                "V": case (row) 4'd3: ascii_row=8'hE7; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h42; 4'd9: ascii_row=8'h24; 4'd10: ascii_row=8'h24; 4'd11: ascii_row=8'h24; 4'd12: ascii_row=8'h18; 4'd13: ascii_row=8'h18; default: ascii_row=8'h00; endcase
                "W": case (row) 4'd3: ascii_row=8'hE7; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h42; 4'd6: ascii_row=8'h42; 4'd7: ascii_row=8'h42; 4'd8: ascii_row=8'h5A; 4'd9: ascii_row=8'h5A; 4'd10: ascii_row=8'h5A; 4'd11: ascii_row=8'h66; 4'd12: ascii_row=8'h66; 4'd13: ascii_row=8'h24; default: ascii_row=8'h00; endcase
                "X": case (row) 4'd3: ascii_row=8'hE7; 4'd4: ascii_row=8'h42; 4'd5: ascii_row=8'h24; 4'd6: ascii_row=8'h24; 4'd7: ascii_row=8'h18; 4'd8: ascii_row=8'h18; 4'd9: ascii_row=8'h18; 4'd10: ascii_row=8'h24; 4'd11: ascii_row=8'h24; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'hE7; default: ascii_row=8'h00; endcase
                "Y": case (row) 4'd3: ascii_row=8'h77; 4'd4: ascii_row=8'h22; 4'd5: ascii_row=8'h22; 4'd6: ascii_row=8'h14; 4'd7: ascii_row=8'h14; 4'd8: ascii_row=8'h08; 4'd9: ascii_row=8'h08; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h08; 4'd12: ascii_row=8'h08; 4'd13: ascii_row=8'h1C; default: ascii_row=8'h00; endcase
                "Z": case (row) 4'd3: ascii_row=8'h7E; 4'd4: ascii_row=8'h21; 4'd5: ascii_row=8'h20; 4'd6: ascii_row=8'h10; 4'd7: ascii_row=8'h10; 4'd8: ascii_row=8'h08; 4'd9: ascii_row=8'h04; 4'd10: ascii_row=8'h04; 4'd11: ascii_row=8'h42; 4'd12: ascii_row=8'h42; 4'd13: ascii_row=8'h3F; default: ascii_row=8'h00; endcase
                ">": case (row) 4'd4: ascii_row=8'h02; 4'd5: ascii_row=8'h04; 4'd6: ascii_row=8'h08; 4'd7: ascii_row=8'h10; 4'd8: ascii_row=8'h20; 4'd9: ascii_row=8'h10; 4'd10: ascii_row=8'h08; 4'd11: ascii_row=8'h04; 4'd12: ascii_row=8'h02; default: ascii_row=8'h00; endcase
                default: ascii_row = 8'h00;
            endcase
        end
    endfunction

    function status_ascii_pixel;
        input [8:0] xpos;
        input [8:0] ypos;
        input [8:0] x0;
        input [8:0] y0;
        input [3:0] line_id;
        reg [8:0] rx;
        reg [8:0] ry;
        reg [3:0] char_idx;
        reg [7:0] row_bits;
        begin
            status_ascii_pixel = 1'b0;
            if (xpos >= x0 && xpos < x0 + 9'd208 &&
                ypos >= y0 && ypos < y0 + 9'd32) begin
                rx = xpos - x0;
                ry = ypos - y0;
                char_idx = rx[7:4];
                row_bits = ascii_row(status_char(line_id, char_idx), ry[4:1]);
                status_ascii_pixel = row_bits[rx[3:1]];
            end
        end
    endfunction

    function [15:0] chinese_row;
        input [1:0] idx;
        input [3:0] row;
        begin
            case (idx)
                2'd0: case (row)
                    4'd0: chinese_row=16'h0080; 4'd1: chinese_row=16'h0080; 4'd2: chinese_row=16'h1FFC; 4'd3: chinese_row=16'h1084;
                    4'd4: chinese_row=16'h1084; 4'd5: chinese_row=16'h1084; 4'd6: chinese_row=16'h1084; 4'd7: chinese_row=16'h1084;
                    4'd8: chinese_row=16'h1FFC; 4'd9: chinese_row=16'h1084; 4'd10: chinese_row=16'h0080; 4'd11: chinese_row=16'h0080;
                    4'd12: chinese_row=16'h0080; 4'd13: chinese_row=16'h0080; default: chinese_row=16'h0000;
                endcase
                2'd1: case (row)
                    4'd0: chinese_row=16'h0080; 4'd1: chinese_row=16'h7FFF; 4'd2: chinese_row=16'h0808; 4'd3: chinese_row=16'h0808;
                    4'd4: chinese_row=16'h0410; 4'd5: chinese_row=16'h0410; 4'd6: chinese_row=16'h0220; 4'd7: chinese_row=16'h0140;
                    4'd8: chinese_row=16'h0080; 4'd9: chinese_row=16'h0140; 4'd10: chinese_row=16'h0220; 4'd11: chinese_row=16'h0410;
                    4'd12: chinese_row=16'h180C; 4'd13: chinese_row=16'h6003; default: chinese_row=16'h0000;
                endcase
                2'd2: case (row)
                    4'd0: chinese_row=16'h2228; 4'd1: chinese_row=16'h2A28; 4'd2: chinese_row=16'h2AA1; 4'd3: chinese_row=16'h2AA2;
                    4'd4: chinese_row=16'h2AA2; 4'd5: chinese_row=16'h2AA8; 4'd6: chinese_row=16'h2AA8; 4'd7: chinese_row=16'h2AA4;
                    4'd8: chinese_row=16'h2AA7; 4'd9: chinese_row=16'h2084; 4'd10: chinese_row=16'h2144; 4'd11: chinese_row=16'h2244;
                    4'd12: chinese_row=16'h2824; 4'd13: chinese_row=16'h1010; default: chinese_row=16'h0000;
                endcase
                default: case (row)
                    4'd0: chinese_row=16'h2408; 4'd1: chinese_row=16'h0408; 4'd2: chinese_row=16'h7FE0; 4'd3: chinese_row=16'h0400;
                    4'd4: chinese_row=16'h040F; 4'd5: chinese_row=16'h07E8; 4'd6: chinese_row=16'h0488; 4'd7: chinese_row=16'h0888;
                    4'd8: chinese_row=16'h0888; 4'd9: chinese_row=16'h08A8; 4'd10: chinese_row=16'h5398; 4'd11: chinese_row=16'h50E8;
                    4'd12: chinese_row=16'h6040; 4'd13: chinese_row=16'h4000; default: chinese_row=16'h0000;
                endcase
            endcase
        end
    endfunction

    function ascii_pixel;
        input [8:0] xpos;
        input [8:0] ypos;
        input [8:0] x0;
        input [8:0] y0;
        input [4:0] line_id;
        input [15:0] value;
        reg [8:0] rx;
        reg [8:0] ry;
        reg [4:0] char_idx;
        reg [7:0] ch;
        reg [7:0] row_bits;
        begin
            ascii_pixel = 1'b0;
            if (xpos >= x0 && xpos < x0 + 9'd208 && ypos >= y0 && ypos < y0 + 9'd32) begin
                rx = xpos - x0;
                ry = ypos - y0;
                char_idx = rx[8:4];
                case (line_id)
                    5'd0: ch = line0_char(char_idx);
                    5'd1: ch = line1_char(char_idx);
                    5'd2: ch = count_char(char_idx[3:0], value);
                    default: ch = digit_line_char(char_idx[3:0]);
                endcase
                row_bits = ascii_row(ch, ry[4:1]);
                ascii_pixel = row_bits[rx[3:1]];
            end
        end
    endfunction

    function chinese_pixel;
        input [8:0] xpos;
        input [8:0] ypos;
        input [8:0] x0;
        input [8:0] y0;
        reg [8:0] rx;
        reg [8:0] ry;
        reg [1:0] char_idx;
        reg [15:0] row_bits;
        begin
            chinese_pixel = 1'b0;
            if (xpos >= x0 && xpos < x0 + 9'd128 && ypos >= y0 && ypos < y0 + 9'd32) begin
                rx = xpos - x0;
                ry = ypos - y0;
                char_idx = rx[6:5];
                row_bits = chinese_row(char_idx, ry[4:1]);
                chinese_pixel = row_bits[rx[4:1]];
            end
        end
    endfunction

    function [15:0] screen_pixel;
        input [8:0] xpos;
        input [8:0] ypos;
        begin
            screen_pixel = 16'h0821;
            if (xpos < 9'd4 || xpos > 9'd235 || ypos < 9'd4 || ypos > 9'd315) begin
                screen_pixel = 16'h07FF;
            end else begin
                if ((selected_field == 3'd0 && ypos >= 9'd42 && ypos < 9'd76) ||
                    (selected_field == 3'd1 && ypos >= 9'd78 && ypos < 9'd112) ||
                    (selected_field == 3'd2 && ypos >= 9'd114 && ypos < 9'd148) ||
                    (selected_field == 3'd3 && ypos >= 9'd150 && ypos < 9'd184) ||
                    (selected_field == 3'd4 && ypos >= 9'd186 && ypos < 9'd220) ||
                    (selected_field == 3'd5 && ypos >= 9'd222 && ypos < 9'd256) ||
                    (selected_field == 3'd6 && ypos >= 9'd258 && ypos < 9'd292)) begin
                    screen_pixel = 16'h2124;
                end

                if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd6, 4'd7))
                    screen_pixel = 16'hFFE0;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd43, 4'd0))
                    screen_pixel = (selected_field == 3'd0) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd79, 4'd1))
                    screen_pixel = (selected_field == 3'd1) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd115, 4'd2))
                    screen_pixel = (selected_field == 3'd2) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd151, 4'd3))
                    screen_pixel = (selected_field == 3'd3) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd187, 4'd4))
                    screen_pixel = (selected_field == 3'd4) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd223, 4'd5))
                    screen_pixel = (selected_field == 3'd5) ? 16'hFFFF : 16'h07FF;
                else if (status_ascii_pixel(xpos, ypos, 9'd16, 9'd259, 4'd6))
                    screen_pixel = (selected_field == 3'd6) ? 16'hFFFF : 16'h07FF;
            end
        end
    endfunction

    function [31:0] delay_ticks;
        input [7:0] ms;
        begin
            case (ms)
                8'd100: delay_ticks = MS_TICKS * 100;
                8'd120: delay_ticks = MS_TICKS * 120;
                default: delay_ticks = 32'd0;
            endcase
        end
    endfunction

    wire [16:0] current_init = init_word(init_idx);
    wire [8:0] current_win = win_word(win_idx);

    always @(posedge clk) begin
        if (!rst_n) begin
            tx_active <= 1'b0;
            tx_done <= 1'b0;
            sclk_r <= 1'b0;
            sda_r <= 1'b0;
            dc_r <= 1'b1;
            cs_r <= 1'b1;
            shifter <= 8'h00;
            bit_idx <= 3'd7;
            half_cnt <= 16'd0;
            phase_high <= 1'b0;
        end else begin
            tx_done <= 1'b0;
            if (tx_start && !tx_active) begin
                tx_active <= 1'b1;
                shifter <= tx_byte;
                bit_idx <= 3'd7;
                half_cnt <= 16'd0;
                phase_high <= 1'b0;
                sclk_r <= 1'b0;
                sda_r <= tx_byte[7];
                dc_r <= tx_dc;
                cs_r <= 1'b0;
            end else if (tx_active) begin
                if (half_cnt == SPI_HALF_CYCLES - 1) begin
                    half_cnt <= 16'd0;
                    if (!phase_high) begin
                        sclk_r <= 1'b1;
                        phase_high <= 1'b1;
                    end else begin
                        sclk_r <= 1'b0;
                        phase_high <= 1'b0;
                        if (bit_idx == 3'd0) begin
                            tx_active <= 1'b0;
                            cs_r <= 1'b1;
                            tx_done <= 1'b1;
                        end else begin
                            bit_idx <= bit_idx - 3'd1;
                            shifter <= {shifter[6:0], 1'b0};
                            sda_r <= shifter[6];
                        end
                    end
                end else begin
                    half_cnt <= half_cnt + 16'd1;
                end
            end
        end
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= ST_RESET_LOW;
            delay_cnt <= MS_TICKS * 100;
            init_idx <= 8'd0;
            win_idx <= 4'd0;
            x <= 9'd0;
            y <= 9'd0;
            pixel <= 16'h0000;
            tx_start <= 1'b0;
            tx_dc <= 1'b1;
            tx_byte <= 8'h00;
            res_r <= 1'b0;
            blk_r <= 1'b0;
            init_done <= 1'b0;
            frame_done <= 1'b0;
        end else begin
            tx_start <= 1'b0;
            frame_done <= 1'b0;

            case (state)
                ST_RESET_LOW: begin
                    res_r <= 1'b0;
                    blk_r <= 1'b0;
                    if (delay_cnt == 32'd0) begin
                        res_r <= 1'b1;
                        delay_cnt <= MS_TICKS * 100;
                        state <= ST_RESET_HIGH;
                    end else begin
                        delay_cnt <= delay_cnt - 32'd1;
                    end
                end

                ST_RESET_HIGH: begin
                    blk_r <= 1'b1;
                    if (delay_cnt == 32'd0) begin
                        state <= ST_INIT_SEND;
                    end else begin
                        delay_cnt <= delay_cnt - 32'd1;
                    end
                end

                ST_INIT_SEND: begin
                    if (!tx_active && !tx_start) begin
                        tx_dc <= current_init[16];
                        tx_byte <= current_init[15:8];
                        tx_start <= 1'b1;
                        state <= ST_INIT_DELAY;
                    end
                end

                ST_INIT_DELAY: begin
                    if (tx_done) begin
                        if (current_init[7:0] != 8'd0)
                            delay_cnt <= delay_ticks(current_init[7:0]);
                        else
                            delay_cnt <= 32'd0;
                    end else if (!tx_active && !tx_start) begin
                        if (delay_cnt != 32'd0) begin
                            delay_cnt <= delay_cnt - 32'd1;
                        end else if (init_idx == INIT_LEN) begin
                            init_done <= 1'b1;
                            win_idx <= 4'd0;
                            state <= ST_WIN_SEND;
                        end else begin
                            init_idx <= init_idx + 8'd1;
                            state <= ST_INIT_SEND;
                        end
                    end
                end

                ST_WIN_SEND: begin
                    if (!tx_active && !tx_start) begin
                        tx_dc <= current_win[8];
                        tx_byte <= current_win[7:0];
                        tx_start <= 1'b1;
                        if (win_idx == 4'd10) begin
                            x <= 9'd0;
                            y <= 9'd0;
                            state <= ST_PIX_START;
                        end else begin
                            win_idx <= win_idx + 4'd1;
                        end
                    end
                end

                ST_PIX_START: begin
                    pixel <= screen_pixel(x, y);
                    state <= ST_PIX_HI;
                end

                ST_PIX_HI: begin
                    if (!tx_active && !tx_start) begin
                        tx_dc <= 1'b1;
                        tx_byte <= pixel[15:8];
                        tx_start <= 1'b1;
                        state <= ST_PIX_LO;
                    end
                end

                ST_PIX_LO: begin
                    if (!tx_active && !tx_start) begin
                        tx_dc <= 1'b1;
                        tx_byte <= pixel[7:0];
                        tx_start <= 1'b1;
                        if (x == LCD_W - 1) begin
                            x <= 9'd0;
                            if (y == LCD_H - 1) begin
                                y <= 9'd0;
                                frame_done <= 1'b1;
                                delay_cnt <= FRAME_GAP_TICKS;
                                state <= ST_FRAME_GAP;
                            end else begin
                                y <= y + 9'd1;
                                state <= ST_PIX_START;
                            end
                        end else begin
                            x <= x + 9'd1;
                            state <= ST_PIX_START;
                        end
                    end
                end

                ST_FRAME_GAP: begin
                    if (delay_cnt == 32'd0) begin
                        win_idx <= 4'd10;
                        state <= ST_WIN_SEND;
                    end else begin
                        delay_cnt <= delay_cnt - 32'd1;
                    end
                end

                default: begin
                    state <= ST_RESET_LOW;
                end
            endcase
        end
    end

endmodule

`default_nettype wire
