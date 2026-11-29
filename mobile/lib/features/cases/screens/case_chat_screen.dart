import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../core/models/case_message.dart';
import '../case_controller.dart';
import '../models/case_model.dart';

class CaseChatScreen extends StatefulWidget {
  const CaseChatScreen({
    super.key,
    required this.caseId,
    required this.pseudonym,
    this.category,
    this.status = 'Open',
  });

  factory CaseChatScreen.fromCase(CaseModel item, {Key? key}) =>
      CaseChatScreen(
        key: key,
        caseId: item.id,
        pseudonym: item.pseudonym,
        category: item.category,
        status: _formatStatus(item.status),
      );

  final String caseId;
  final String pseudonym;
  final String? category;
  final String status;

  static String _formatStatus(CaseStatus status) {
    switch (status) {
      case CaseStatus.open:
        return 'Open';
      case CaseStatus.inProgress:
        return 'In Progress';
      case CaseStatus.closed:
        return 'Closed';
    }
  }

  @override
  State<CaseChatScreen> createState() => _CaseChatScreenState();
}

class _CaseChatScreenState extends State<CaseChatScreen> {
  final _messageController = TextEditingController();
  final _scrollController = ScrollController();
  bool _sending = false;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadInitialMessages());
  }

  Future<void> _loadInitialMessages() async {
    await context.read<CaseController>().loadMessages(widget.caseId);
    if (!mounted) return;
    setState(() => _loading = false);
    _scrollToBottom();
  }

  Future<void> _send() async {
    final text = _messageController.text.trim();
    if (text.isEmpty || _sending) return;

    setState(() => _sending = true);
    try {
      await context.read<CaseController>().sendMessage(
            caseId: widget.caseId,
            body: text,
          );
      if (!mounted) return;
      _messageController.clear();
      _scrollToBottom();
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not send message. Please try again.'),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => _sending = false);
      }
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 200),
        curve: Curves.easeOut,
      );
    });
  }

  String _formatTime(DateTime dateTime) {
    final local = dateTime.toLocal();
    final hh = local.hour.toString().padLeft(2, '0');
    final mm = local.minute.toString().padLeft(2, '0');
    return '$hh:$mm';
  }

  @override
  void dispose() {
    _messageController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final messages = context.watch<CaseController>().messagesFor(widget.caseId);

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Chat: ${widget.pseudonym}'),
            if (widget.category != null && widget.category!.isNotEmpty)
              Text(
                '${widget.category} • ${widget.status}',
                style: Theme.of(context).textTheme.labelSmall,
              ),
          ],
        ),
      ),
      body: Column(
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            color: Colors.amber[50],
            child: const Row(
              children: [
                Icon(Icons.shield_outlined, size: 16, color: Colors.brown),
                SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Pseudonymous chat — phone numbers, emails, and IDs are scrubbed on-device.',
                    style: TextStyle(fontSize: 12, color: Colors.brown),
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : messages.isEmpty
                    ? const Center(
                        child: Text('No messages yet. Start the conversation.'),
                      )
                    : ListView.builder(
                        controller: _scrollController,
                        padding: const EdgeInsets.all(16),
                        itemCount: messages.length,
                        itemBuilder: (context, index) =>
                            _MessageBubble(
                              message: messages[index],
                              timeLabel: _formatTime(messages[index].createdAt),
                            ),
                      ),
          ),
          SafeArea(
            top: false,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.grey[100],
                border: Border(top: BorderSide(color: Colors.grey[300]!)),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _messageController,
                      textInputAction: TextInputAction.send,
                      minLines: 1,
                      maxLines: 4,
                      onSubmitted: (_) => _send(),
                      decoration: const InputDecoration(
                        hintText: 'Write a confidential message...',
                        border: InputBorder.none,
                      ),
                    ),
                  ),
                  IconButton(
                    tooltip: 'Send message',
                    icon: _sending
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.send),
                    onPressed: _sending ? null : _send,
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({
    required this.message,
    required this.timeLabel,
  });

  final CaseMessage message;
  final String timeLabel;

  @override
  Widget build(BuildContext context) {
    final isStudent = message.isStudent;
    return Align(
      alignment: isStudent ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 6),
        padding: const EdgeInsets.all(12),
        constraints: BoxConstraints(
          maxWidth: MediaQuery.of(context).size.width * 0.78,
        ),
        decoration: BoxDecoration(
          color: isStudent ? Colors.indigo[100] : Colors.grey[200],
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          crossAxisAlignment:
              isStudent ? CrossAxisAlignment.end : CrossAxisAlignment.start,
          children: [
            Text(
              isStudent ? 'Me' : 'Counselor',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.bold,
                color: isStudent ? Colors.indigo[900] : Colors.black54,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              message.body,
              style: const TextStyle(fontSize: 14),
            ),
            const SizedBox(height: 4),
            Text(
              timeLabel,
              style: const TextStyle(fontSize: 10, color: Colors.black54),
            ),
          ],
        ),
      ),
    );
  }
}
