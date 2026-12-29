// Thin binding for TLS 1.3 settings unavailable through Python ssl.
#include <openssl/ssl.h>
#include <openssl/err.h>
#include <openssl/x509v3.h>
#include <strings.h>

SSL_CTX *configure(const char *crt,const char *key,const char *ca,
                   const char *cipher,const char *group,const char *sig) {
    SSL_CTX *c=SSL_CTX_new(TLS_method());
    if (!c) return NULL;
    SSL_CTX_set_verify(c,SSL_VERIFY_PEER|SSL_VERIFY_FAIL_IF_NO_PEER_CERT,NULL);
    SSL_CTX_set_session_cache_mode(c,SSL_SESS_CACHE_OFF);
    if (!SSL_CTX_set_min_proto_version(c,TLS1_3_VERSION) ||
        !SSL_CTX_set_max_proto_version(c,TLS1_3_VERSION) ||
        !SSL_CTX_set_num_tickets(c,0) ||
        !SSL_CTX_set_max_early_data(c,0) ||
        !SSL_CTX_set_ciphersuites(c,cipher) ||
        !SSL_CTX_set1_groups_list(c,group) ||
        !SSL_CTX_set1_sigalgs_list(c,sig) ||
        !SSL_CTX_load_verify_locations(c,ca,NULL) ||
        !SSL_CTX_use_certificate_file(c,crt,SSL_FILETYPE_PEM) ||
        !SSL_CTX_use_PrivateKey_file(c,key,SSL_FILETYPE_PEM) ||
        !SSL_CTX_check_private_key(c)) {
        SSL_CTX_free(c);
        return NULL;
    }
    return c;
}
int tickets(SSL_CTX *c, const unsigned char *scope) {
    SSL_CTX_set_session_cache_mode(c,SSL_SESS_CACHE_BOTH|SSL_SESS_CACHE_NO_INTERNAL);
    SSL_CTX_set_timeout(c,300);
    SSL_CTX_clear_options(c,SSL_OP_ALLOW_NO_DHE_KEX);
    return SSL_CTX_set_session_id_context(c,scope,16) &&
           SSL_CTX_set_max_early_data(c,0) && SSL_CTX_set_num_tickets(c,1);
}
SSL_SESSION *snapshot(SSL *s) {
    SSL_SESSION *ticket=SSL_get_session(s);
    if (!ticket || !SSL_SESSION_has_ticket(ticket) ||
        !SSL_SESSION_is_resumable(ticket) || SSL_SESSION_get_max_early_data(ticket)) return NULL;
    return SSL_SESSION_dup(ticket);
}
SSL *connect_peer(SSL_CTX *c,int fd,int server,const char *peer,
                  const char *cipher,const char *group,const char *keytype,SSL_SESSION *ticket,int expected) {
    SSL *s=SSL_new(c);
    if (!s) return NULL;
    SSL_set_hostflags(s,X509_CHECK_FLAG_NO_WILDCARDS|X509_CHECK_FLAG_NEVER_CHECK_SUBJECT);
    if ((ticket && !SSL_set_session(s,ticket)) || !SSL_set1_host(s,peer) || !SSL_set_fd(s,fd) ||
        (server?SSL_accept(s):SSL_connect(s))!=1 ||
        SSL_get_verify_result(s)!=X509_V_OK || SSL_version(s)!=TLS1_3_VERSION ||
        SSL_session_reused(s)!=expected ||
        SSL_get_early_data_status(s)!=SSL_EARLY_DATA_NOT_SENT || !SSL_get0_peer_certificate(s) ||
        X509_check_host(SSL_get0_peer_certificate(s),peer,0,
            X509_CHECK_FLAG_NO_WILDCARDS|X509_CHECK_FLAG_NEVER_CHECK_SUBJECT,NULL)!=1 ||
        !EVP_PKEY_is_a(X509_get0_pubkey(SSL_get0_peer_certificate(s)),keytype) ||
        !SSL_get0_group_name(s) || strcasecmp(group,SSL_get0_group_name(s)) ||
        strcmp(cipher,SSL_get_cipher_name(s))) {
        SSL_free(s);
        return NULL;
    }
    return s;
}
unsigned long long volume(SSL *s) {
    return BIO_number_written(SSL_get_wbio(s))+BIO_number_read(SSL_get_rbio(s));
}
