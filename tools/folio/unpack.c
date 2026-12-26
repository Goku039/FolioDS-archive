// Folio DS signed updates. Accept a fixed list of flat regular USTAR members.
// Stage only into an empty directory. Never pass an untrusted path to tar.
// The signature covers every byte through the last padded payload member.
#include <openssl/evp.h>
#include <openssl/pem.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>

static const struct { const char *name; size_t limit; } files[] = {
    {"board", 64}, {"VERSION", 64}, {"boot-confirm", 16},
    {"rk3568-anbernic-rg-ds-plus.dtb", 1024*1024}, {"Image", 32*1024*1024},
    {"rootfs.squashfs", 256*1024*1024}, {"sha256sums", 2048}, {"folio.sig", 64}
};
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"Folio update rejected at check %d\n",__LINE__); return 1; } } while(0)

int main(int argc, char **argv) {
    // key.pem, package, [empty staging dir]. No staging dir means verify only.
    REQUIRE(argc == 3 || argc == 4);
    FILE *key = fopen(argv[1], "r");
    REQUIRE(key);
    EVP_PKEY *pk = PEM_read_PUBKEY(key, NULL, NULL, NULL);
    fclose(key);
    REQUIRE(pk && EVP_PKEY_is_a(pk, "ED25519"));
    FILE *in = fopen(argv[2], "rb");
    struct stat st;
    REQUIRE(in && !fstat(fileno(in), &st) && S_ISREG(st.st_mode));
    if (argc == 4) REQUIRE(!chdir(argv[3]));
    EVP_MD_CTX *hash = EVP_MD_CTX_new(), *verify = EVP_MD_CTX_new();
    REQUIRE(hash && verify && EVP_DigestInit_ex(hash, EVP_sha256(), NULL));
    unsigned char manifest[2048];
    size_t manifest_len = 0;
    unsigned char block[65536], sig[64], digest[32];
    const size_t n = sizeof(files) / sizeof(files[0]);
    for (size_t i = 0; i < n; ++i) {
        int signed_part = i+1 < n;
        REQUIRE(fread(block,1,512,in) == 512);
        REQUIRE(!memcmp(block,files[i].name,strlen(files[i].name)+1));
        REQUIRE(block[156]=='0' && !memcmp(block+257,"ustar",5) && !block[345]);
        size_t len=0;
        for (int j=124;j<135;j++) {
            REQUIRE(block[j]>='0' && block[j]<='7');
            len=len*8+block[j]-'0';
        }
        REQUIRE(!block[135] && len && len<=files[i].limit);
        if (!signed_part) {
            REQUIRE(len==64 && fread(sig,1,64,in)==64);
            break;
        }
        REQUIRE(EVP_DigestUpdate(hash,block,512));
        FILE *out = NULL;
        if (argc==4) {
            int fd=open(files[i].name,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
            REQUIRE(fd>=0);
            out=fdopen(fd,"wb");
            REQUIRE(out);
        }
        while (len) {
            size_t k=len>sizeof(block)?sizeof(block):len, padded=(k+511)&~(size_t)511;
            REQUIRE(fread(block,1,padded,in)==padded);
            REQUIRE(EVP_DigestUpdate(hash,block,padded));
            if (i == n-2) { memcpy(manifest,block,k); manifest_len=k; }
            if (out) REQUIRE(fwrite(block,1,k,out)==k);
            len-=k;
        }
        if (out) REQUIRE(!fflush(out) && !fsync(fileno(out)) && !fclose(out));
    }
    unsigned int bytes=0;
    REQUIRE(EVP_DigestFinal_ex(hash,digest,&bytes) && bytes==32);
    REQUIRE(EVP_DigestVerifyInit(verify,NULL,NULL,NULL,pk)==1);
    REQUIRE(EVP_DigestVerify(verify,sig,sizeof(sig),digest,sizeof(digest))==1);
    // Only tar zero padding may follow. Reject short or concatenated archives.
    long pad=st.st_size-ftell(in);
    REQUIRE(pad>=448+1024 && pad<16384 && st.st_size%512==0);
    while (pad--) REQUIRE(fgetc(in)==0);
    REQUIRE(fgetc(in)==EOF && !ferror(in));
    fclose(in);
    EVP_MD_CTX_free(hash);
    EVP_MD_CTX_free(verify);
    EVP_PKEY_free(pk);
    // Emit the signed manifest directly to private RAM, not the shared card.
    REQUIRE(manifest_len && fwrite(manifest,1,manifest_len,stdout)==manifest_len && !fflush(stdout));
    return 0;
}
