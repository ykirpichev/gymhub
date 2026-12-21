module tb;
    logic clk=0, reset=1;
    logic [31:0] pc, insn, addr, store_data, load_data, retire_pc, retire_insn, write_data;
    logic [4:0] write_rd;
    logic mem_read, mem_write, mem_ready, retire, reg_write, stall, redirect;
    logic bus_valid, bus_write, bus_ready;
    logic [31:0] bus_addr, bus_wdata, bus_rdata;
    logic [31:0] rom [1024], ram [256];
    int gap, pause;
    cpu core (.*);
    cache dut (.*);
    assign insn = rom[pc[11:2]];
    assign bus_ready = pause == 0;
    assign bus_rdata = bus_ready ? ram[bus_addr[9:2]] : 32'hdeadbeef;
    wire request = mem_read || mem_write;
    wire hold = request && !mem_ready;
    logic pending=0, blocked=0;
    logic [97:0] held;
    logic [65:0] offered;

    always @(posedge clk) begin
        if (reset) pause <= gap;
        else begin
            if (pc[1:0] != 0 || pc >= 4096) $fatal(1,"fetch %h",pc);
            if (request && (addr[1:0] != 0 || addr >= 1024 || (mem_read && mem_write)))
                $fatal(1,"bad CPU request %h",addr);
            if (pending && held != {pc,mem_read,mem_write,addr,store_data})
                $fatal(1,"CPU changed held request");
            if (blocked && offered != {bus_valid,bus_write,bus_addr,bus_wdata})
                $fatal(1,"RAM offer changed before acceptance");
            if (hold && (retire || reg_write)) $fatal(1,"commit during hold");
            if (mem_ready && !request) $fatal(1,"spurious completion");
            pending <= hold;
            held <= {pc,mem_read,mem_write,addr,store_data};
            blocked <= bus_valid && !bus_ready;
            offered <= {bus_valid,bus_write,bus_addr,bus_wdata};
            if (bus_valid) begin
                if (!hold || bus_addr[1:0] != 0 || bus_addr >= 1024)
                    $fatal(1,"unexpected RAM request %h",bus_addr);
                if (!bus_ready) pause <= pause-1;
                else begin
                    pause <= gap;
                    $display("BUS %0d %08x %08x",bus_write,bus_addr,bus_write ? bus_wdata : bus_rdata);
                    if (bus_write) ram[bus_addr[9:2]] <= bus_wdata;
                end
            end
            if (hold) $display("WAIT");
            if (mem_ready) $display("CPU %0d %08x %08x",mem_write,addr,mem_write ? store_data : load_data);
        end
    end

    initial begin
        if (!$value$plusargs("gap=%d",gap)) gap=0;
        $readmemh("program.hex",rom);
        $readmemh("data.hex",ram);
        #5 clk=1;
        #5 clk=0;
        reset=0;
        for (int cycle=1; cycle<=10000; cycle++) begin
            #4;
            if ($test$plusargs("csv"))
                $display("SAMPLE %0d %b %b %0d %0d %b %b %b %b %0d %b %0d %b",
                         cycle, request, mem_write, addr, store_data, hold, mem_ready,
                         bus_valid, bus_ready, bus_addr, bus_write, bus_write ? bus_wdata : bus_rdata, retire);
            if (request)
                $display("EDGE %5d %6d   %b   %7s   %d      %b     %b     %b    %4d",
                         cycle,addr,mem_ready,dut.phase.name(),dut.beat,bus_valid,bus_ready,bus_write,bus_addr);
            if (retire) begin
                $display("RET %08x %08x %0d %08x",retire_pc,retire_insn,
                         reg_write ? write_rd : 0,reg_write ? write_data : 0);
                if (retire_insn == 32'h0000006f) begin
                    for (int i=0; i<4; i++) if (dut.valid[i])
                        for (int j=0; j<4; j++)
                            $display("LINE %0d %0d %0d %0d %08x",i,j,dut.tag[i],dut.dirty[i],dut.words[i][j]);
                    for (int i=0; i<256; i++) $display("RAM %08x",ram[i]);
                    $display("CYCLES %0d",cycle);
                    $finish;
                end
            end
            #1 clk=1;
            #5 clk=0;
        end
        $fatal(1,"timeout waiting for sentinel");
    end
endmodule
