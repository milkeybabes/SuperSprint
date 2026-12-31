-- Read-only Super Sprint driver trace. Keep the notifier handles alive.
local m=manager.machine
local ram=m.devices[":maincpu"].spaces["program"]
local screen=m.screens[":screen"]
local function b(a) return ram:read_u8(a) end
local function w(a) return ram:read_u16(a) end
local out=assert(io.open("SS_attract.csv","w"))
local names={"frame","state","demo","page","course","slot","clock","selector","start","accel_clock","hold","request","live","queued","site","contact","cursor","irq","gate_dir","gate_clock","gate_lock"}
for i=0,3 do
 for _,key in ipairs({"object","x","y","heading","angle","speed","flags","mode","laps","progress","saved_x","saved_y","expected","cell","next_cell","partner","close","route","travel_x","travel_y","spanners"}) do
  names[#names+1]=key..i
 end
end
out:write(table.concat(names,","),"\n")
local function tick()
 local f=screen:frame_number()
 if b(0x198)~=1 or b(0x199)~=1 then return end
 local r={f,b(0x4f0),b(0x198),b(0x199),b(0x4f6),b(0x532),b(0x514),b(0x517),
          b(0x1b4),b(0xe7f),b(0x4f4),b(0x504),w(0xeb4),w(0xeb6),w(0xeb8),
          w(0xeb2),b(0xdac),b(0x185),b(0xe62),w(0xd9a),b(0xd8d)}
 for i=0,3 do
  -- AD7E maps the driver to the motion object before indexing the two arrays.
  local obj=b(0xb62+i)
  local j=2*i
  local values={obj,w(0x76c+obj*2),w(0x7ac+obj*2),w(0xd10+j),w(0xd08+j),w(0xbee+j),w(0xbe6+j),b(0xbb0+i),b(0x5bc+i),w(0xcb8+j),w(0xc2e+j),w(0xc36+j),
                b(0xe56+i),w(0xe2e+j),w(0xe36+j),w(0xcd0+j),b(0xcf4+i),
                b(0xe8e+i),w(0xcf8+j),w(0xd00+j),b(0xe00+i)}
  for _,v in ipairs(values) do r[#r+1]=v end
 end
 out:write(table.concat(r,","),"\n")
 if f%60==0 then out:flush() end
end
local function close() if out then out:close() out=nil end end
ss_attract={}
ss_attract.frame=emu.add_machine_frame_notifier(tick)
ss_attract.stop=emu.add_machine_stop_notifier(close)
