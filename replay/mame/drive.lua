-- Read-only Super Sprint driver trace. Keep the notifier handles alive.
local m=manager.machine
local ram=m.devices[":maincpu"].spaces["program"]
local screen=m.screens[":screen"]
local function b(a) return ram:read_u8(a) end
local function w(a) return ram:read_u16(a) end
local function signed(v,n) return v>=n/2 and v-n or v end
local out=assert(io.open("SS_drive.csv","w"))
local names={"frame","state","clock","selector","dial","steer","phase","previous","pedal","low","high","calibrated","target"}
for i=0,3 do
 for _,key in ipairs({"object","x","y","heading","angle","speed","flags","mode","laps","progress","saved_x","saved_y"}) do
  names[#names+1]=key..i
 end
end
out:write(table.concat(names,","),"\n")
local function tick()
 local f=screen:frame_number()
 local r={f,b(0x4f0),b(0x514),b(0x517),signed(b(0xd72),256),signed(b(0xd74),256),signed(w(0xd78),65536),signed(w(0xd80),65536),b(0xfb4),b(0xfae),b(0xfaf),b(0xfb8),b(0xc8e)}
 for i=0,3 do
  -- AD7E maps the driver to the motion object before indexing the two arrays.
  local obj=b(0xb62+i)
  local j=2*i
  local values={obj,w(0x76c+obj*2),w(0x7ac+obj*2),w(0xd10+j),w(0xd08+j),w(0xbee+j),w(0xbe6+j),b(0xbb0+i),b(0x5bc+i),w(0xcb8+j),w(0xc2e+j),w(0xc36+j)}
  for _,v in ipairs(values) do r[#r+1]=v end
 end
 out:write(table.concat(r,","),"\n")
 if f%60==0 then out:flush() end
end
local function close() if out then out:close() out=nil end end
ss_drive={}
ss_drive.frame=emu.add_machine_frame_notifier(tick)
ss_drive.stop=emu.add_machine_stop_notifier(close)
