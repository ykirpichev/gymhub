// Microelectronics and Chip Design
// Simulate with Verilator 5 and a C++ toolchain
//   $ verilator --binary --top-module tb event_counter.sv
//   $ ./obj_dir/Vtb
// Only event_counter is hardware. The testbench supplies input and checks output.
`timescale 1ns/1ps
module event_counter (
    input wire clk, reset, en,
    output reg [1:0] q
);
    always @(posedge clk) begin
        if (reset)
            q <= 2'd0;
        else if (en && q != 2'd3)
            q <= q + 2'd1;
    end
endmodule

module tb;
    logic clk = 0, reset, en;
    wire [1:0] q;
    event_counter dut (.clk(clk), .reset(reset), .en(en), .q(q));

    task automatic tick(input bit rst, input bit enable, input logic [1:0] expected);
        reset = rst;
        en = enable;
        #5 clk = 1;
        #1;
        if (q !== expected)
            $fatal(1, "t=%0t reset=%b en=%b expected=%b got=%b", $time, rst, enable, expected, q);
        #4 clk = 0;
    endtask

    initial begin
        // Establish the lab's initial 00, then replay its eight edges.
        tick(1, 0, 0);
        tick(0, 1, 1);
        tick(0, 0, 1);
        tick(0, 1, 2);
        tick(0, 1, 3);
        tick(0, 1, 3);
        tick(1, 1, 0);
        tick(0, 1, 1);
        tick(0, 0, 1);

        // Reach each state from reset, then try each {reset, en} combination.
        for (int state = 0; state < 4; state++) begin
            for (int pair = 0; pair < 4; pair++) begin
                tick(1, 0, 0);
                for (int step = 1; step <= state; step++)
                    tick(0, 1, step[1:0]);
                case (pair[1:0])
                    2'b00: tick(0, 0, state[1:0]);
                    2'b01: tick(0, 1, state == 3 ? 2'd3 : state[1:0] + 2'd1);
                    2'b10: tick(1, 0, 0);
                    2'b11: tick(1, 1, 0);
                endcase
            end
        end
        $display("PASS - eight lab edges and all 16 state/input combinations");
        $finish;
    end
endmodule
