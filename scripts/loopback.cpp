// Local component benchmark only. Dedicated temporary CA and one client identity.
#include <openssl/ssl.h>
#include <openssl/err.h>
#include <arpa/inet.h>
#include <netinet/tcp.h>
#include <sys/socket.h>
#include <unistd.h>
#include <signal.h>
#include <chrono>
#include <iostream>
#include <vector>
#include <thread>
#include <fstream>
#include <string>

using namespace std;
using Clock=chrono::steady_clock;
static void check(bool b) {
    if(!b){ERR_print_errors_fp(stderr); exit(2);}
}
static SSL_CTX* context(string role, const char* group) {
    SSL_CTX *ctx=SSL_CTX_new(TLS_method());
    check(ctx && SSL_CTX_set_min_proto_version(ctx,TLS1_3_VERSION));
    check(SSL_CTX_set1_groups_list(ctx,group));
    check(SSL_CTX_load_verify_locations(ctx,"ca.pem",nullptr));
    SSL_CTX_set_verify(ctx,SSL_VERIFY_PEER|SSL_VERIFY_FAIL_IF_NO_PEER_CERT,nullptr);
    SSL_CTX_set_num_tickets(ctx,0);
    check(SSL_CTX_use_certificate_file(ctx,(role+".pem").c_str(),SSL_FILETYPE_PEM));
    check(SSL_CTX_use_PrivateKey_file(ctx,(role+".key").c_str(),SSL_FILETYPE_PEM));
    return ctx;
}
static SSL* session(SSL_CTX* ctx,int fd,const char* hostname) {
    int one=1;
    check(!setsockopt(fd,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one)));
    SSL *ssl=SSL_new(ctx);
    check(ssl && SSL_set_fd(ssl,fd) && SSL_set1_host(ssl,hostname));
    return ssl;
}
static void receive(SSL* ssl,vector<char>& data) {
    size_t n=0;
    while(n<data.size()){
        int k=SSL_read(ssl,data.data()+n,data.size()-n);
        check(k>0);
        n+=k;
    }
}
int main(int argc,char**argv) {
    check(argc==3);
    signal(SIGPIPE,SIG_IGN);
    ifstream in("model.bin",ios::binary);
    vector<char> data((istreambuf_iterator<char>(in)),{});
    check(!data.empty());
    auto server=context("server",argv[1]), client=context(argv[2],argv[1]);
    int listener=socket(AF_INET,SOCK_STREAM,0);
    sockaddr_in addr{};
    addr.sin_family=AF_INET;addr.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
    socklen_t len=sizeof(addr);
    check(::bind(listener,(sockaddr*)&addr,len)==0 && listen(listener,1)==0);
    check(!getsockname(listener,(sockaddr*)&addr,&len));
    for(int j=0;j<31;j++) {
        thread peer([&](){
            int fd=accept(listener,nullptr,nullptr);
            check(fd>=0);
            SSL* ssl=session(server,fd,"site.local");
            check(SSL_accept(ssl)==1 && SSL_get_verify_result(ssl)==X509_V_OK);
            char ack=1;check(SSL_write(ssl,&ack,1)==1);
            vector<char> copy(data.size());
            receive(ssl,copy);
            check(SSL_write(ssl,copy.data(),copy.size())==(int)copy.size());
            SSL_shutdown(ssl);SSL_free(ssl);close(fd);
        });
        int fd=socket(AF_INET,SOCK_STREAM,0);
        check(connect(fd,(sockaddr*)&addr,len)==0);
        SSL* ssl=session(client,fd,"server.local");
        auto start=Clock::now();
        check(SSL_connect(ssl)==1 && SSL_get_verify_result(ssl)==X509_V_OK);
        char token=0;
        check(SSL_read(ssl,&token,1)==1 && token==1);
        auto handshake=Clock::now();
        vector<char> echo(data.size());
        check(SSL_write(ssl,data.data(),data.size())==(int)data.size());
        receive(ssl,echo);
        auto end=Clock::now();
        check(echo==data);
        string negotiated=SSL_get0_group_name(ssl);
        check(!strcasecmp(negotiated.c_str(),argv[1]));
        if(j>0)cout<<negotiated<<","<<j<<","<<chrono::duration<double,micro>(handshake-start).count()<<","<<chrono::duration<double,micro>(end-handshake).count()<<","<<BIO_number_written(SSL_get_wbio(ssl))+BIO_number_read(SSL_get_rbio(ssl))<<","<<data.size()<<endl;
        ofstream("echo.bin",ios::binary).write(echo.data(),echo.size());
        SSL_shutdown(ssl);SSL_free(ssl);close(fd);peer.join();
    }
    close(listener);SSL_CTX_free(client);SSL_CTX_free(server);
}
