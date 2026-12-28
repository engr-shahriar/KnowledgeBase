-- Lab-এর নমুনা data। সব নম্বর 555-01xx: কল্পিত, কারও নয়।
SET @ip = '172.30.7.10';

-- ১. System: PJSIP, ConfBridge, HTML report, custom field, API চালু
-- recording_dtmf_muting=1 দিলে recording MixMonitor দিয়ে হয়। Ubuntu-র Asterisk-এ পুরনো Monitor নেই।
UPDATE system_settings SET allowed_sip_stacks='PJSIP', first_login_trigger='N', active_voicemail_server=@ip,
  custom_fields_enabled='1', vdc_agent_api_active='1', recording_dtmf_muting='1', agent_whisper_enabled='1', report_default_format='HTML', enable_queuemetrics_logging='0',
  default_phone_registration_password='LabPhone2026', default_phone_login_password='LabPhone2026', default_server_password='LabServer2026';
UPDATE servers SET asterisk_version='20.6.0', conf_engine='CONFBRIDGE', max_vicidial_trunks=60, outbound_calls_per_second=5,
  local_gmt='-5.00', conf_secret='LabServer2026', rebuild_conf_files='Y', rebuild_music_on_hold='N' WHERE server_ip=@ip;

-- ২. ৩০০টা ConfBridge ঘর: 9600000 থেকে 9600299
INSERT INTO vicidial_confbridges (conf_exten, server_ip, extension)
  SELECT 9600000 + seq, @ip, '' FROM seq_0_to_299;

-- ৩. কোন area code কোন সময়ে (পুরো তালিকা ADMIN_area_code_populate.pl আনে)
INSERT INTO vicidial_phone_codes (country_code,country,areacode,state,GMT_offset,DST,DST_range,geographic_description,tz_code,php_tz) VALUES
  (1,'USA','202','DC','-5','Y','SSM-FSN','Washington DC','EST','America/New_York'),
  (1,'USA','213','CA','-8','Y','SSM-FSN','Los Angeles','PST','America/Los_Angeles'),
  (1,'USA','312','IL','-6','Y','SSM-FSN','Chicago','CST','America/Chicago');

-- ৪. মানুষ: admin, দুজন agent, API user
UPDATE vicidial_users SET pass='LabAdmin2026', modify_leads='1', modify_campaigns='1', modify_lists='1', modify_scripts='1',
  modify_filters='1', modify_ingroups='1', modify_usergroups='1', modify_remoteagents='1', modify_servers='1', modify_call_times='1',
  modify_shifts='1', modify_phones='1', modify_carriers='1', modify_labels='1', modify_statuses='1', modify_voicemail='1',
  modify_audiostore='1', modify_moh='1', modify_tts='1', modify_inbound_dids='1', modify_contacts='1', modify_colors='1',
  modify_custom_dialplans='1', modify_auto_reports='1', modify_ip_lists='1', custom_fields_modify='1', view_reports='1',
  export_reports='1', download_lists='1', access_recordings='1', callcard_admin='1', delete_from_dnc='1', vdc_agent_api_access='1',
  delete_users='1', delete_user_groups='1', delete_lists='1', delete_campaigns='1', delete_ingroups='1', delete_remote_agents='1',
  ast_delete_phones='1', delete_scripts='1', delete_filters='1', delete_call_times='1', delete_inbound_dids='1' WHERE user='6666';
INSERT INTO vicidial_user_groups SET user_group='AGENTS', group_name='Lab agents', allowed_campaigns=' LABOUT LABMAN - -',
  agent_status_viewable_groups=' --ALL-GROUPS-- ', admin_viewable_groups=' ---ALL--- ', admin_viewable_call_times=' ---ALL--- ';
INSERT INTO vicidial_users (user,pass,full_name,user_level,user_group,phone_login,phone_pass,active,agentcall_manual,closer_campaigns,hotkeys_active) VALUES
  ('1001','LabAgent2026','Rahim','1','AGENTS','cc101','LabPhone2026','Y','1',' SUPPORT - ','1'),
  ('1002','LabAgent2026','Karima','1','AGENTS','cc102','LabPhone2026','Y','1',' SUPPORT - ','1');
INSERT INTO vicidial_users (user,pass,full_name,user_level,user_group,active,vdc_agent_api_access,modify_leads,modify_lists,view_reports,load_leads,api_only_user,export_reports,modify_users) VALUES
  ('apiuser','LabApi2026','API only','8','ADMIN','Y','1','1','1','1','1','1','1','1');

-- ৫. দুটো agent ফোন (pstn container নিজে register করে, নিজে ধরে)
-- VICIdial নিজে gs102 নামে একটা নমুনা ফোন (১০২) দিয়ে রাখে, তাই dialplan number 8101, 8102
INSERT INTO phones (extension,dialplan_number,voicemail_id,server_ip,login,pass,status,active,phone_type,fullname,protocol,template_id,conf_secret,outbound_cid,voicemail_timezone) VALUES
  ('cc101','8101','8101',@ip,'cc101','LabPhone2026','ACTIVE','Y','Lab phone','Lab phone 101','PJSIP','','LabPhone2026','2025550100','eastern'),
  ('cc102','8102','8102',@ip,'cc102','LabPhone2026','ACTIVE','Y','Lab phone','Lab phone 102','PJSIP','','LabPhone2026','2025550100','eastern');

-- ৬. নকল provider
INSERT INTO vicidial_server_carriers (carrier_id,carrier_name,registration_string,template_id,account_entry,protocol,globals_string,dialplan_entry,server_ip,active) VALUES
('LABPSTN','Lab fake provider','','--NONE--',
'[labpstn]\ntype=aor\ncontact=sip:172.30.7.20:5060\nqualify_frequency=15\n\n[labpstn]\ntype=identify\nendpoint=labpstn\nmatch=172.30.7.20\n\n[labpstn]\ntype=endpoint\ncontext=trunkinbound\ndisallow=all\nallow=ulaw\ndtmf_mode=rfc4733\ndirect_media=no\ntrust_id_inbound=yes\nsend_rpid=yes\naors=labpstn',
'PJSIP','LABTRUNK=labpstn',
'exten => _91NXXNXXXXXX,1,AGI(agi://127.0.0.1:4577/call_log)\nexten => _91NXXNXXXXXX,n,Dial(PJSIP/${EXTEN:1}@${LABTRUNK},${CAMPDTO},To)\nexten => _91NXXNXXXXXX,n,Hangup()',
@ip,'Y');

-- ৭. দুটো campaign: LABOUT নিজে call করে, LABMAN-এ agent নিজে করে
INSERT INTO vicidial_campaigns (campaign_id,campaign_name,active,lead_order,allow_closers,hopper_level,auto_dial_level,local_call_time,dial_timeout,
  dial_prefix,campaign_cid,campaign_vdad_exten,campaign_rec_exten,campaign_recording,dial_method,dial_statuses,drop_action,scheduled_callbacks,
  campaign_allow_inbound,closer_campaigns,xfer_groups,campaign_script,manual_dial_list_id,campaign_changedate,agent_pause_codes_active) VALUES
 ('LABOUT','Lab outbound','Y','DOWN','Y',20,'1','24hours',22,'9','2025550100','8368','8309','ALLFORCE','RATIO',' NEW NA B DROP -','AUDIO','Y','Y',' SUPPORT -',' SUPPORT AGENTDIRECT -','LABSCRIPT',998,NOW(),'Y'),
 ('LABMAN','Lab manual','Y','DOWN','Y',20,'0','24hours',30,'9','2025550100','8368','8309','ALLFORCE','MANUAL',' NEW -','AUDIO','Y','N',' SUPPORT -',' SUPPORT AGENTDIRECT -','LABSCRIPT',998,NOW(),'Y');
INSERT INTO vicidial_campaign_stats (campaign_id) VALUES ('LABOUT'),('LABMAN');
INSERT INTO vicidial_pause_codes (pause_code,pause_code_name,billable,campaign_id) VALUES
  ('TEA','Tea break','NO','LABOUT'),('PRAYER','Prayer','NO','LABOUT'),('COACH','Coaching','YES','LABOUT');
INSERT INTO vicidial_campaign_hotkeys (status,hotkey,status_name,selectable,campaign_id) VALUES
  ('NI','1','Not Interested','Y','LABOUT'),('SALE','2','Sale Made','Y','LABOUT'),('A','3','Answering Machine','Y','LABOUT');
INSERT INTO vicidial_scripts (script_id,script_name,active,script_text) VALUES
 ('LABSCRIPT','Lab greeting','Y','Hello --A--first_name--B--, this is --A--fullname--B-- from ABC Company.<br>Your city is --A--city--B--. Is this a good time?');

-- ৮. ৪০টা lead। শেষ অঙ্ক ঠিক করে গ্রাহক কী করবে (pstn/extensions.conf)
INSERT INTO vicidial_lists (list_id,list_name,campaign_id,active,list_changedate) VALUES (1001,'Lab leads','LABOUT','Y',NOW()),(1002,'Lab manual leads','LABMAN','Y',NOW());
INSERT INTO vicidial_list (entry_date,status,list_id,phone_code,phone_number,first_name,last_name,city,state,country_code,gmt_offset_now,called_since_last_reset,vendor_lead_code)
  SELECT NOW(),'NEW',1001,'1',CONCAT('20255501',LPAD(seq,2,'0')),CONCAT('Customer',seq),'Lab','Washington','DC','USA','-5.00','N',CONCAT('LAB',seq) FROM seq_10_to_49;
INSERT INTO vicidial_list (entry_date,status,list_id,phone_code,phone_number,first_name,last_name,city,state,country_code,gmt_offset_now,called_since_last_reset)
  SELECT NOW(),'NEW',1002,'1',CONCAT('20255501',LPAD(seq,2,'0')),CONCAT('Manual',seq),'Lab','Washington','DC','USA','-5.00','N' FROM seq_60_to_69;

-- ৯. Inbound: DID 2025550190 → SUPPORT in-group
INSERT INTO vicidial_inbound_groups (group_id,group_name,group_color,active,next_agent_call,ingroup_script,drop_call_seconds,call_time_id,ingroup_recording_override,ingroup_rec_filename) VALUES
  ('SUPPORT','Lab support','lightgreen','Y','longest_wait_time','LABSCRIPT',120,'24hours','ALLFORCE','FULLDATE_CUSTPHONE_AGENT');
INSERT INTO vicidial_inbound_dids (did_pattern,did_description,did_active,did_route,group_id,call_handle_method,agent_search_method,list_id,campaign_id,phone_code) VALUES
  ('2025550190','Lab support line','Y','IN_GROUP','SUPPORT','CIDLOOKUP','LB',999,'LABOUT','1');

-- ১০. Call Menu (IVR): DID 2025550191 → LABMENU, ১ চাপলে SUPPORT, কিছু না চাপলে বিদায়
INSERT INTO vicidial_call_menu (menu_id,menu_name,menu_prompt,menu_timeout,menu_timeout_prompt,menu_invalid_prompt,menu_repeat,menu_time_check,call_time_id,track_in_vdac,custom_dialplan_entry,tracking_group,dtmf_log) VALUES
  ('LABMENU','Lab IVR','sip-silence|demo-congrats',5,'','',1,'0','24hours','1','','CALLMENU','1');
INSERT INTO vicidial_call_menu_options (menu_id,option_value,option_description,option_route,option_route_value,option_route_value_context) VALUES
  ('LABMENU','1','Support','INGROUP','SUPPORT','CIDLOOKUPRC,LB,999,LABOUT,1,,,'),
  ('LABMENU','2','Bye','HANGUP','vm-goodbye',''),
  ('LABMENU','TIMEOUT','Bye','HANGUP','vm-goodbye','');
INSERT INTO vicidial_inbound_dids (did_pattern,did_description,did_active,did_route,menu_id) VALUES
  ('2025550191','Lab IVR line','Y','CALLMENU','LABMENU');

UPDATE vicidial_campaigns SET three_way_dial_prefix='9', manual_dial_prefix='9' WHERE campaign_id IN ('LABOUT','LABMAN');
