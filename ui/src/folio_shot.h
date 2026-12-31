#pragma once
#include <zlib.h>
#include <cstring>
#include <fstream>
namespace banana::folio {
// The two images are part of the normal resume commit. Decode on the
// existing artwork worker, with a bounded input and exactly one panel out.
inline rnds::Bitmap shot(const std::string& uri) {
	auto sep=uri.find(':',12);
	if (sep==std::string::npos) return {};
	const auto path=uri.substr(sep+1);
	const bool lower=uri[11]=='1';
	const bool mst=path.size()>4 && path.compare(path.size()-4,4,".mst")==0;
	if (!mst && (path.size()<4 || path.compare(path.size()-4,4,".dss")!=0)) return {};
	std::ifstream in(path+(mst?".pic":""),std::ios::binary);
	if(!in) return {};
	constexpr int n=256*192;
	rnds::Bitmap result{256,192,false,std::vector<uint8_t>(4*n)};
	if(mst) {
		in.seekg(0,std::ios::end);
		if (in.tellg()!=8*n) return {};
		in.seekg(lower?4*n:0);
		if (!in.read((char*)result.px.data(),4*n)) return {};
		for(int i=0;i<4*n;i+=4) {
			std::swap(result.px[i],result.px[i+2]);
			result.px[i+3]=255;
		}
	} else {
		char hdr[68];
		if (!in.read(hdr,sizeof hdr) || memcmp(hdr,"DraStic-SaveState",17)) return {};
		std::vector<uint16_t> pixels(2*n);
		std::vector<uint8_t> bytes(32768);
		z_stream z{};
		if (inflateInit(&z)!=Z_OK) return {};
		z.next_out=(Bytef*)pixels.data(); z.avail_out=4*n;
		int rc=Z_OK;
		while (rc==Z_OK && z.avail_out && z.total_in<1024*1024) {
			if (!z.avail_in) {
				in.read((char*)bytes.data(),bytes.size());
				z.avail_in=in.gcount(); z.next_in=bytes.data();
				if(!z.avail_in) break;
			}
			rc=inflate(&z,Z_NO_FLUSH);
		}
		const bool ok=(rc==Z_OK || rc==Z_STREAM_END) && z.total_out>=unsigned(lower?4*n:2*n);
		inflateEnd(&z);
		if(!ok) return {};
		for(int i=0;i<n;i++) {
			unsigned v=pixels[(lower?n:0)+i];
			auto* p=&result.px[i*4];
			p[0]=(v>>11)*255/31; p[1]=((v>>5)&63)*255/63; p[2]=(v&31)*255/31; p[3]=255;
		}
	}
	return result;
}
}
