// Exercise Folio's metadata writer in the source check's temporary directory.
#include "folio_shelf.h"
#include <cassert>
#include <csignal>
#include <iostream>
#include <sys/resource.h>

int main(int argc, char** argv)
{
	using namespace banana::folio;
	assert(argc==2);
	std::string dir=argv[1];
	Choices file;
	file.pins[3]="@sd2/Folder/B.nds";
	file.marks["A.nds"]=3;
	assert(file.save(dir));

	setenv("TZ","UTC",1);
	tzset();
	PlayDays log;
	log.record(dir,"A.nds",1709164799,1709164800);
	assert(log.days.count(20240228) && log.days.count(20240229));
	setenv("TZ","IST-5:30",1);
	tzset();
	assert(localDay(1709144999)==20240228 && localDay(1709145000)==20240229);

	// Simulate a full card after writing the first three bytes. The limit
	// affects only this process. The original choices must remain intact.
	signal(SIGXFSZ,SIG_IGN);
	struct rlimit limit{3,3};
	assert(setrlimit(RLIMIT_FSIZE,&limit)==0);
	Choices updated=file;
	updated.marks["B.nds"]=1;
	assert(!updated.save(dir));
	Choices check;
	assert(check.read(dir) && file.pins==check.pins && file.marks==check.marks);
	std::cout<<"PASS leap day, IST midnight, short write and previous choices retained\n";
}
