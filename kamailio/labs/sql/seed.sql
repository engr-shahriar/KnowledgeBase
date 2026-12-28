-- চারটা ফোন। ha1 = MD5(username:realm:password)
INSERT INTO subscriber (username, domain, password, ha1, ha1b) VALUES
 ('1001','lab.test','', MD5('1001:lab.test:pass1001'), MD5('1001@lab.test:lab.test:pass1001')),
 ('1002','lab.test','', MD5('1002:lab.test:pass1002'), MD5('1002@lab.test:lab.test:pass1002')),
 ('1003','lab.test','', MD5('1003:lab.test:pass1003'), MD5('1003@lab.test:lab.test:pass1003')),
 ('1004','lab.test','', MD5('1004:lab.test:pass1004'), MD5('1004@lab.test:lab.test:pass1004'));

-- বিশ্বস্ত IP: group 1 = provider, group 2 = PBX
INSERT INTO address (grp, ip_addr, mask, port, tag) VALUES
 (1,'172.30.0.50',32,0,'provider'), (2,'172.30.0.11',32,0,'pbx1'), (2,'172.30.0.12',32,0,'pbx2');

-- PBX-এর দল 1 (Module 13)
INSERT INTO dispatcher (setid, destination, flags, priority, attrs, description) VALUES
 (1,'sip:172.30.0.11:5060',0,10,'duid=pbx1;weight=50','PBX 1'),
 (1,'sip:172.30.0.12:5060',0,10,'duid=pbx2;weight=50','PBX 2');

-- কোন prefix কোন provider-এ (Module 14)। gwid 1 ইচ্ছা করে মৃত ঠিকানা, যেন failover দেখা যায়
INSERT INTO dr_gateways (gwid, type, address, strip, pri_prefix, attrs, description) VALUES
 (1,1,'172.30.0.60:5060',0,'','cheap','সস্তা, কিন্তু মৃত'),
 (2,1,'172.30.0.50:5060',0,'','good','ভালো provider'),
 (3,1,'172.30.0.50:5060',0,'','login','password চায় এমন provider');
INSERT INTO dr_rules (groupid, prefix, timerec, priority, routeid, gwlist, description) VALUES
 ('1','880','',1,'0','1,2','Bangladesh: আগে সস্তা, তারপর ভালো'),
 ('1','1','',1,'0','3','USA');

-- নম্বর এক ধরনে আনা (Module 14): 017... ও 0088017... দুটোই 88017...
INSERT INTO dialplan (dpid, pr, match_op, match_exp, match_len, subst_exp, repl_exp, attrs) VALUES
 (1,1,1,'^01[3-9][0-9]{8}$',0,'^0(1[3-9][0-9]{8})$','880\\1','bd-mobile'),
 (1,2,1,'^00[1-9][0-9]{6,14}$',0,'^00(.*)$','\\1','intl'),
 (1,3,1,'^\\+[1-9][0-9]{6,14}$',0,'^\\+(.*)$','\\1','e164');

-- Kamailio নিজে provider-এ login করবে (Module 14)
INSERT INTO uacreg (l_uuid,l_username,l_domain,r_username,r_domain,realm,auth_username,auth_password,auth_proxy,expires,contact_addr) VALUES
 ('trunk1','trunk1','lab.test','trunk1','172.30.0.50','','trunk1','trunkpass','sip:172.30.0.50:5060',120,'172.30.0.5:5060');

-- দুটো tenant (Module 30)
INSERT INTO domain (domain, did) VALUES ('red.test','red'), ('blue.test','blue');
INSERT INTO subscriber (username, domain, password, ha1, ha1b) VALUES
 ('100','red.test','', MD5('100:red.test:redpass'), ''), ('101','red.test','', MD5('101:red.test:redpass'), ''),
 ('100','blue.test','', MD5('100:blue.test:bluepass'), ''), ('101','blue.test','', MD5('101:blue.test:bluepass'), '');

-- হিসাবের বাড়তি column (Module 19)
ALTER TABLE acc ADD COLUMN src_user VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN src_ip VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN dst_user VARCHAR(64) NOT NULL DEFAULT '';
ALTER TABLE missed_calls ADD COLUMN src_user VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN src_ip VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN dst_user VARCHAR(64) NOT NULL DEFAULT '';
ALTER TABLE acc_cdrs ADD COLUMN src_user VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN dst_user VARCHAR(64) NOT NULL DEFAULT '', ADD COLUMN callid VARCHAR(255) NOT NULL DEFAULT '';
