// Blocking write-back data cache. The source holds the request until mem_ready.
module cache (
    input logic clk, reset, mem_read, mem_write,
    input logic [31:0] addr, store_data,
    output logic mem_ready,
    output logic [31:0] load_data,
    output logic bus_valid, bus_write,
    output logic [31:0] bus_addr, bus_wdata,
    input logic bus_ready,
    input logic [31:0] bus_rdata
);
    typedef enum logic [1:0] {LOOKUP, DRAIN, FILL} phase_t;
    phase_t phase;
    logic [1:0] beat;
    logic valid [4], dirty [4];
    logic [3:0] tag [4];
    logic [31:0] words [4][4];
    wire [1:0] row = addr[5:4];
    wire [1:0] slot = addr[3:2];
    wire [3:0] key = addr[9:6];
    wire request = mem_read || mem_write;
    logic hit;

    always_comb begin
        hit = 0;
        load_data = 0;
        bus_valid = 0;
        bus_write = 0;
        bus_addr = 0;
        bus_wdata = 0;
        // LAB 1: Compare the selected tag and valid bit. Select the requested word.
        hit = valid[row] && tag[row] == key;
        load_data = words[row][slot];
        // END LAB
        // LAB 1: Present one aligned read per FILL beat, even when paused.
        if (phase == FILL) begin
            bus_valid = 1;
            bus_addr = {addr[31:4], beat, 2'b00};
        end
        // END LAB
        // LAB 3: Present the victim address and data throughout DRAIN.
        if (phase == DRAIN) begin
            bus_valid = 1;
            bus_write = 1;
            bus_addr = {22'b0, tag[row], row, beat, 2'b00};
            bus_wdata = words[row][beat];
        end
        // END LAB
        mem_ready = !reset && request && phase == LOOKUP && hit;
        if (reset) bus_valid = 0;
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            phase <= LOOKUP;
            beat <= 0;
            for (int i=0; i<4; i++) begin
                valid[i] <= 0;
                dirty[i] <= 0;
            end
        end else case (phase)
            LOOKUP: if (request) begin
                if (hit) begin
                    // LAB 2: Commit a store once, preserving the three other words.
                    if (mem_write) begin
                        words[row][slot] <= store_data;
                        dirty[row] <= 1;
                    end
                    // END LAB
                end else begin
                    beat <= 0;
                    // LAB 1: Start a clean refill. In stage 3 divert dirty victims first.
                    if (valid[row] && dirty[row]) phase <= DRAIN;
                    else begin
                        valid[row] <= 0;
                        phase <= FILL;
                    end
                    // END LAB
                end
            end
            DRAIN: if (bus_valid && bus_ready) begin
                // LAB 3: Advance only on acceptance. Transfer ownership after beat 3.
                if (beat == 3) begin
                    valid[row] <= 0;
                    dirty[row] <= 0;
                    phase <= FILL;
                end
                beat <= beat + 2'd1;
                // END LAB
            end
            FILL: if (bus_valid && bus_ready) begin
                // LAB 1: Capture a word. Install a complete clean line, then replay.
                words[row][beat] <= bus_rdata;
                if (beat == 3) begin
                    valid[row] <= 1;
                    dirty[row] <= 0;
                    tag[row] <= key;
                    phase <= LOOKUP;
                end
                beat <= beat + 2'd1;
                // END LAB
            end
            default: phase <= LOOKUP;
        endcase
    end
endmodule
