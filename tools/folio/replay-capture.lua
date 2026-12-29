-- Host QA only. Configure a fresh private folder, then load after starting
-- the exact BK2 in read-only playback. Never share the resulting captures.
local out = "REPLACE_WITH_ABSOLUTE_DIRECTORY/"
local schedule = nil
if not schedule then
    schedule = {}
    for n=1,32 do schedule[n]=600*n end
end
local start = schedule[1]
assert(not out:find("REPLACE_WITH") and out:sub(-1)=="/")
assert(start>=3 and #schedule>=1 and #schedule<=64)
for n=2,#schedule do assert(schedule[n]>=schedule[n-1]+3) end
local domain = "Main RAM"
local size = 4194304
local function fresh(path)
    local f = io.open(path,"rb")
    if f then f:close() error("Use a fresh session directory") end
end
local function check()
    assert(emu.getsystemid()=="NDS" and movie.mode()=="PLAY","Need DS playback")
    assert(memory.getmemorydomainsize(domain)==size,"Need DS main RAM")
end
check()
local name = movie.filename()
local hash = gameinfo.getromhash():upper()
assert(#hash==32 or #hash==40,"Missing game identifier")
local length = movie.length()
assert(emu.framecount()<start and start+1<length,"Choose a later start or restart movie")
fresh(out.."session.txt")
local meta = assert(io.open(out.."session.txt","w"))
meta:write(hash,"\n",length,"\n",name:match("[^/\\]+$"),"\n")
meta:close()
local function advance(target)
    while emu.framecount()<target do
        assert(movie.mode()=="PLAY","Movie ended")
        emu.frameadvance()
    end
    check()
    assert(emu.framecount()==target and movie.filename()==name and
           movie.length()==length and gameinfo.getromhash():upper()==hash,"Playback changed")
end
local function picture(path)
    fresh(path)
    client.screenshot(path)
end
for _,frame in ipairs(schedule) do
    if frame+1>=length then break end
    local prefix=out..string.format("%09d",frame)
    advance(frame-1)
    picture(prefix.."-before.png")
    advance(frame)
    fresh(prefix..".ram")
    local file=assert(io.open(prefix..".ram","wb"))
    for i=0,size-1,1024 do
        local bytes=memory.read_bytes_as_array(i,1024,domain)
        assert(#bytes==1024)
        assert(file:write(string.char(table.unpack(bytes))))
    end
    assert(file:close())
    advance(frame+1)
    picture(prefix.."-after.png")
end
